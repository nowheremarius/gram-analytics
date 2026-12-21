import os
from core import *


def valid_cursor(row):
    return (isinstance(row,list) and len(row)==3 and
            all(type(x)==int and 0<=x<=MAX_ID for x in row) and
            (row[0]<row[1]<=row[2] if row[1] else row[2]==0))


def coverage(st,a,code,scope,filters,selection=None):
    prefix='full:'+str(a)+':'
    counts=dict(saved=0,pending=0,invalid=0,missing=0)
    peers={c for c,cat in st.db.execute('select c,cat from chat where a=?',(a,))
           if (not scope or scope==cat) and (not code or code==c)
           and c not in filters['exclude'] and cat not in filters['hide']}
    for k,v in st.db.execute('select k,v from kv where k glob ?',(prefix+'*',)):
        c=k[len(prefix):]
        if (scope or code) and c not in peers:
            continue
        peers.discard(c)
        try:
            row=json.loads(v)
        except ValueError:
            row=None
        counts['saved']+=1
        if not valid_cursor(row):
            counts['invalid']+=1
        elif row[1]:
            counts['pending']+=1
    counts['missing']=len(peers)
    last=st.get('complete:'+str(a),0)
    state='partial'
    if selection is None:
        selection=st.get('collection:'+str(a),{})
    if selection.get('mode','full')=='full' and selection.get('depth','all')=='all' and last and not st.get('incomplete:'+str(a)) and counts['saved'] and not any(counts[k] for k in ('missing','pending','invalid')) and not filters['days']:
        state='stale' if time.time()-last>86400 else 'complete'
    return dict(counts,last=last,state=state)


def diagnostics(st,a,verify=False):
    db=st.db
    start=time.perf_counter()
    chats,contacts=db.execute("select count(*),sum(cat='person') from chat where a=?",(a,)).fetchone()
    count_token=repr((a,st.get('epoch:*'),st.get('epoch:'+str(a)),
                      tuple(db.execute('select c,v from revision where a=? order by c',(a,)))))
    st.count_token=count_token
    n=read_piece(st,a,'count',count_token)
    if verify or not getattr(st,'defer_count',False):
        n=db.execute('select count(*) from msg where a=?',(a,)).fetchone()[0]
    out=dict(build='2.0.0',schema=db.execute('pragma user_version').fetchone()[0],
             sqlite=sqlite3.sqlite_version,bytes=db.execute('pragma page_count').fetchone()[0]*db.execute('pragma page_size').fetchone()[0],
             chats=chats,people=contacts or 0,mode=db.execute('pragma journal_mode').fetchone()[0],
             messages=n,
             quality=coverage(st,a,'','',options({})),checked=None)
    if verify:
        if hasattr(st,'stage'):st.stage(1)
        out['checked']=db.execute('pragma quick_check').fetchone()==('ok',)
        out['orphans']=db.execute('select count(*) from msg m where a=? and not exists(select 1 from chat h where h.a=m.a and h.c=m.c)',(a,)).fetchone()[0]
    out['ms']=round((time.perf_counter()-start)*1000,1)
    return out


def snapshots(folder):
    return sorted([name for name in os.listdir(folder)
                   if re.fullmatch(r'GA-(?:auto|manual)-[0-9]{20}\.sqlite',name)],reverse=True)


def snapshot(db,folder,stop,auto=False):
    name=('GA-auto-' if auto else 'GA-manual-')+datetime.now().strftime('%Y%m%d%H%M%S%f')+'.sqlite'
    path=os.path.join(folder,name)
    tmp=path+'.partial'
    def progress(status,left,total):
        if stop():
            raise InterruptedError()
    with open(tmp,'xb'):
        pass
    try:
        copy=sqlite3.connect(tmp)
        try:
            db.backup(copy,pages=512,progress=progress)
            copy.execute('pragma journal_mode=delete')
            if copy.execute('pragma quick_check').fetchone()!=('ok',):
                raise ValueError('integrity')
        finally:
            copy.close()
        os.replace(tmp,path)
    finally:
        if os.path.isfile(tmp):
            os.remove(tmp)
    return path


def restore_snapshot(st,folder,name,stop):
    # Only plugin-owned snapshots. Keep a verified rollback point before replacement.
    if name not in snapshots(folder):
        raise ValueError('snapshot')
    path=os.path.join(folder,name)
    if os.path.islink(path):
        raise ValueError('path')
    src=sqlite3.connect(path)
    try:
        src.execute('pragma trusted_schema=off')
        src.execute('pragma query_only=on')
        schema="select name,sql from sqlite_master where name not like 'sqlite_%' order by name"
        src.execute('begin')
        current=list(st.db.execute(schema))
        incoming=list(src.execute(schema))
        optional={'msg_extra','clear_extra'}
        missing={k for k,_ in current}-{k for k,_ in incoming}
        if (missing not in (set(),optional,optional|{'filtered_edit'},{'filtered_edit'}) or
                incoming!=[row for row in current if row[0] not in missing] or
                src.execute('pragma user_version').fetchone()!=(2,) or
                src.execute('pragma quick_check').fetchone()!=('ok',)):
            raise ValueError('snapshot')
        cfg=options(json.loads(src.execute("select coalesce((select v from kv where k='settings'),'{}')").fetchone()[0]))
        snapshot(st.db,folder,stop)
        if stop():
            raise InterruptedError()
        src.backup(st.db)
        for name in ('filtered_edit','msg_extra','clear_extra'):
            if name in missing:
                st.db.execute(dict(current)[name])
        st.cfg=cfg
        st.today=None
        with st.db:
            st.put('epoch:*',time.time_ns())
            st.invalidate()
    finally:
        src.close()
