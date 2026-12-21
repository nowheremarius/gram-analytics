import json
import re
import sqlite3
import time
from collections import Counter
from datetime import date, datetime, timedelta

MEDIA = ('photo','video','voice','round','document','audio','gif','sticker')
KINDS = ('text', *MEDIA, 'other')
CATEGORIES = ('person','group','channel','bot','saved')
DEFAULT = dict(lang='ru', theme='dark', pause=False, days=0, exclude=[], hide=[], skip=[])
MAX_ID = 2**31 - 1
DAY = timedelta(days=1)
BLOCK=32768


def stamp(day):
    return int(datetime.combine(day, datetime.min.time()).timestamp())


def label(value):
    clean = re.sub(r'[\x00-\x1f\u202a-\u202e\u2066-\u2069]', '', str(value or ''))[:90].strip()
    return '' if re.search(r'(?:\d[\s()+.−-]*){7}', clean) else clean


def options(values):
    result = dict(DEFAULT,collectHidden=values.get('collectHidden') is True)
    for key, allowed in [('lang', ('ru','en')), ('theme', ('dark','light','graphite')), ('days',(0,30,90,180,365,730)), ('pause',(True,False))]:
        if values.get(key) in allowed:
            result[key] = values[key]
    for key, allowed in [('hide',CATEGORIES), ('skip',KINDS)]:
        result[key] = [v for v in allowed if v in values.get(key,[])]
    result['exclude'] = [v for v in values.get('exclude',[]) if re.fullmatch('[ugc][1-9][0-9]{0,14}',v)]
    return result


# Only count allowlisted tokens. Counts remain sensitive even without the source text.
VOCABULARY=frozenset('привет пока спасибо пожалуйста хорошо да нет ладно ок приветствую доброе утро вечер ночь hello hey thanks please okay yes no bye morning night'.split())
EMOJI=frozenset('😂😅😭🤣🔥👍❤😍🙏😊🤔😁😎🤝💯🥲🙃😆✨😢😄🎉🥰🤩')

def word_counts(body):
    counts=Counter({'@sample':1})
    cleaned=re.sub(r'\S*(?:[.:/@]|[0-9])\S*',' ',body.lower())
    for word in re.findall(r'\w+',cleaned):
        if word in VOCABULARY:
            counts[word]+=1
    counts.update(ch for ch in cleaned if ch in EMOJI)
    return dict(counts)


class EditedEvent(tuple):
    # Keep wire timestamps transient until the row is committed. Old tuples remain valid.
    pass


def event(a, c, category, name, mid, ts, out, kind, body='', size=None, ms=None, reply=False, fwd=False, edit=False,analyze=False):
    if not (0 < int(mid) <= MAX_ID and 0 < int(a) < 10**15 and 1370000000 <= int(ts) <= time.time()+86400):
        return
    if category not in CATEGORIES or not re.fullmatch('[ugc][1-9][0-9]{0,14}',c):
        return
    if kind not in KINDS:
        kind = 'other'
    if isinstance(body, list):
        body = ''.join(v if isinstance(v,str) else str(v.get('text','')) for v in body)
    body = body or ''
    row=(int(a),c,int(mid),int(ts),int(bool(out)),kind,len(body),len(body.split()),
            int(size) if size and 0<int(size)<10**11 else None,
            int(ms) if ms and 0<int(ms)<10**10 else None,
            int(bool(reply)),int(bool(fwd)),int(bool(edit)),category,label(name))
    if analyze:
        row=row+(word_counts(body),)
    if edit and str(edit).isdigit() and int(ts)<=int(edit)<=time.time()+86400:
        row=EditedEvent(row)
        row.edited_at=int(edit)
    return row


def next_uid(items):
    return str(max(time.time_ns(),1+max((int(x['uid']) for x in items),default=0)))


def anonymize(db,a,stats,lang):
    prefix='Чат ' if lang=='ru' else 'Chat '
    labels={code:prefix+str(i) for i,(code,) in enumerate(
        db.execute('select c from chat where a=? order by c',(a,)),1)}
    return dict(stats,rows=[dict(row,name=labels.get(row['c'],prefix)) for row in stats['rows']])


def read_piece(st,a,name,token):
    if not getattr(st,'reader',False) or getattr(st,'bypass',False):
        return
    row=st.db.execute('select payload from summary where key glob ? and length(payload)<=4194304 limit 1',
                      (f'fast6:{a}:{name}',)).fetchone()
    if row:
        try:
            from hashlib import sha256
            expected,body=json.loads(row[0])
            if expected==sha256((token+body).encode()).hexdigest():
                return json.loads(body)
        except (ValueError,TypeError):
            pass


def write_piece(st,a,name,token,value):
    from hashlib import sha256
    target=getattr(st,'publisher',None)
    if target is None or getattr(st,'syncing',False):
        return
    body=json.dumps(value,ensure_ascii=False,separators=(',',':'),default=str)
    if len(body.encode())>3500000:
        return
    payload=json.dumps([sha256((token+body).encode()).hexdigest(),body],ensure_ascii=False)
    # A late read cannot overwrite a newer revision even for append-only checkpoints.
    rev=dict(st.db.execute('select c,v from revision where a=?',(a,)))
    epochs=list(st.db.execute("select k,v from kv where k in ('epoch:*',?) order by k",(f'epoch:{a}',)))
    prefix=f'fast6:{a}:'
    try:
        with target:
            target.execute('begin immediate')
            if dict(target.execute('select c,v from revision where a=?',(a,)))!=rev or list(
                    target.execute("select k,v from kv where k in ('epoch:*',?) order by k",(f'epoch:{a}',)))!=epochs:
                return
            if name.startswith('score:'):
                target.execute('delete from summary where key glob ?',(prefix+'score:*',))
            target.execute('replace into summary values(?,?)',(prefix+name,payload))
            target.execute("delete from summary where key glob 'fast6:*' and rowid not in "
                           "(select rowid from summary where key glob 'fast6:*' order by rowid desc limit 32)")
    except sqlite3.OperationalError:
        pass


def analytic_filters(cfg):
    return tuple(tuple(cfg.get(k,())) for k in ('exclude','hide','skip'))+(cfg.get('days',0),)


def local_slot(t,last,stamp_hour):
    # Reuse a local hour only for whole-hour offsets, as in dialog_buckets.
    if t//3600==stamp_hour:
        return last,stamp_hour
    dt=datetime.fromtimestamp(t)
    return dt,t//3600 if dt.minute*60+dt.second==t%3600 else -1



class Store:
    def __init__(self, path):
        self.db = db = sqlite3.connect(path, timeout=4)
        db.execute('pragma journal_mode=WAL')
        db.execute('pragma secure_delete=ON')
        db.execute('pragma synchronous=NORMAL')
        db.execute('pragma cache_size=-32768')
        db.execute('pragma wal_autocheckpoint=8192')
        version = db.execute('pragma user_version').fetchone()[0]
        if version > 2:
            raise ValueError('schema')
        if version < 1:
            db.executescript("""
            BEGIN;
            CREATE TABLE msg(a INTEGER,c TEXT,id INTEGER,t INTEGER,o INTEGER,k TEXT,n INTEGER,w INTEGER,
              b INTEGER,ms INTEGER,r INTEGER,f INTEGER,e INTEGER,PRIMARY KEY(a,c,id)) WITHOUT ROWID;
            CREATE INDEX timeline ON msg(a,t);
            CREATE INDEX dialogue ON msg(a,c,t);
            CREATE TABLE chat(a INTEGER,c TEXT,cat TEXT,name TEXT,PRIMARY KEY(a,c)) WITHOUT ROWID;
            CREATE TABLE kv(k TEXT PRIMARY KEY,v TEXT);
            PRAGMA user_version=1;
            COMMIT;""")
        if version < 2:
            db.executescript("""
            BEGIN;
            CREATE TABLE legacy(d TEXT,slot TEXT,inc INTEGER,sent INTEGER,attempts INTEGER,hours TEXT,PRIMARY KEY(d,slot));
            CREATE TABLE summary(key TEXT PRIMARY KEY, payload TEXT);
            PRAGMA user_version=2;
            COMMIT;""")
        # Revisions protect cached blocks when a reader overlaps a write transaction.
        db.execute("""create table if not exists revision(
            a integer,c text,v integer,primary key(a,c)) without rowid""")
        db.execute("""create table if not exists vocabulary(
            a integer,c text,d integer,k text,token text,n integer,
            primary key(a,c,d,k,token)) without rowid""")
        db.execute('''create table if not exists rollup(a integer,c text,part integer,tag text,body blob,
                     primary key(a,c,part)) without rowid''')
        db.execute('''create table if not exists edit_clock(a integer,c text,id integer,edited integer,
                     primary key(a,c,id)) without rowid''')
        db.execute('''create trigger if not exists clear_edit_clock after delete on msg when old.e=1
                     begin delete from edit_clock where a=old.a and c=old.c and id=old.id; end''')
        db.execute('''create table if not exists removed(a integer,c text,id integer,t integer,
                     primary key(a,c,id)) without rowid''')
        db.execute('''create table if not exists filtered_edit(a integer,c text,id integer,t integer,edited integer,
                     primary key(a,c,id)) without rowid''')
        db.execute('''create table if not exists msg_extra(a integer,c text,id integer,author integer,sticker integer,pack integer,reactions text,
                     primary key(a,c,id)) without rowid''')
        db.execute('''create trigger if not exists clear_extra after delete on msg
                     begin delete from msg_extra where a=old.a and c=old.c and id=old.id; end''')
        self.cfg = options(self.get('settings',{}))
        self.today = None
        self.prune()

    def get(self,key,default=None):
        row = self.db.execute('select v from kv where k=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self,key,value):
        self.db.execute('replace into kv values(?,?)',(key,json.dumps(value)))

    def notice(self,a,kind,n=0):
        k='inbox:'+str(a)
        inbox=self.get(k,dict(items=[]))
        if not inbox.get('muted'):
            inbox['items']=[[int(time.time()),kind,n],*inbox['items'][:49]]
            inbox['unread']=True
            with self.db:
                self.put(k,inbox)

    def invalidate(self,a=None):
        if a:
            self.db.execute('delete from rollup where a=?',(a,))
        else:
            self.db.execute('delete from rollup')
        # Rotating the epoch also covers accounts imported by an attached staging DB.
        key='epoch:'+str(a or '*')
        self.put(key,self.get(key,0)+1)
        self.db.execute('delete from summary')

    def cutoff(self,days):
        return stamp(self.today-DAY*(days-1)) if days else 0

    def prune(self,owner=None):
        self.today=date.today()
        self.cut=self.cutoff(self.cfg['days'])
        with self.db:
            owners=[owner] if owner else [r[0] for r in self.db.execute('select distinct a from chat union select distinct a from removed union select distinct a from filtered_edit')]
            for a in owners:
                cut=self.cutoff(self.filters(a)['days'])
                if cut:
                    n=self.db.execute('delete from msg where a=? and t<?',(a,cut)).rowcount
                    self.db.execute('delete from vocabulary where a=? and d<?',(a,cut))
                    self.db.execute('delete from filtered_edit where a=? and t<?',(a,cut))
                    self.db.execute('delete from removed where a=? and t<?',(a,cut))
                    if n:
                        self.put('incomplete:'+str(a),True)
                        self.db.execute('delete from chat where a=? and not exists(select 1 from msg where a=chat.a and c=chat.c)',(a,))
                        self.invalidate(a)
            # Versioned overview snapshots validate the account revisions on read.
            self.db.execute("delete from summary where key not glob 'overview:*' and key not glob 'fast6:*'")

    def orphans(self):
        self.db.execute('delete from chat where not exists(select 1 from msg where a=chat.a and c=chat.c)')

    def configure(self,cfg):
        self.cfg = options(cfg)
        with self.db:
            self.put('settings',self.cfg)
            self.prune()

    def filters(self,a):
        return options(dict(self.get('settings',{}),**self.get('filters:'+str(a),{})))

    def selected_filters(self,a,uid):
        cfg=self.filters(a)
        if uid:
            group=next((x for x in self.get('groups:'+str(a),[]) if x['uid']==uid),None)
            if not group:
                raise ValueError('category')
            keep=set(group['members'])
            cfg['exclude']=sorted(set(cfg['exclude'])|{r[0] for r in self.db.execute('select c from chat where a=?',(a,)) if r[0] not in keep})
        return cfg

    def change_group(self,a,q):
        key='groups:'+str(a)
        groups=self.get(key,[])
        uid=q.get('uid')
        if not a or uid and not any(g['uid']==uid for g in groups):
            raise ValueError('category')
        groups=[g for g in groups if g['uid']!=uid]
        if not (uid and q.get('remove') is True):
            title=str(q.get('title','')).strip()[:48]
            color=q.get('color','')
            if not title or len(groups)>=64 or not re.fullmatch('#[0-9a-fA-F]{6}',color):
                raise ValueError('category')
            valid={c for c, in self.db.execute("select c from chat where a=? and cat='person'",(a,))}
            members=sorted(set(q['members']))
            if not members or not valid.issuperset(members):
                raise ValueError('members')
            groups.append(dict(uid=uid or next_uid(groups),title=title,color=color,
                               icon=str(q.get('icon',''))[:4],members=members))
        with self.db:
            self.put(key,groups)

    def save_template(self,a,request):
        if not a:
            raise ValueError('account')
        name=request.get('name')
        if not isinstance(name,str) or not name.strip() or len(name)>48 or not name.isprintable():
            raise ValueError('name')
        name=name.strip()
        key='templates:'+str(a)
        templates=self.get(key,[])
        rest=[r for r in templates if r['name']!=name]
        if request.get('remove') is not True:
            blocks=request.get('blocks')
            if (not isinstance(blocks,list) or not 1<=len(blocks)<=5 or
                any(k not in ('overview','top','balance','media','sent') for k in blocks) or
                len(set(blocks))!=len(blocks) or len(rest)>=20 or
                request.get('ratio') not in ('1:1','4:5','9:16','16:9') or
                request.get('tone') not in ('dark','paper','blue') or
                request.get('format') not in ('pdf','png')):
                raise ValueError('template')
            rest.append(dict(name=name,blocks=blocks,ratio=request['ratio'],tone=request['tone'],format=request['format']))
        with self.db:
            self.put(key,rest)

    def save_navigation(self,a,layout):
        if not a or not isinstance(layout,dict):
            raise ValueError('navigation')
        clean={}
        for key in ('order','pinned','hidden','folded'):
            ids=layout.get(key)
            limit=4 if key=='folded' else 22
            if (not isinstance(ids,list) or len(ids)>limit or
                any(type(i)!=int or not 0<=i<limit for i in ids) or len(set(ids))!=len(ids)):
                raise ValueError('navigation')
            clean[key]=ids
        if (set(clean['order']) not in (set(range(22)),set(range(22))-{2}) or set(clean['hidden']).intersection([0,8]+clean['pinned'])):
            raise ValueError('navigation')
        with self.db:
            self.put('navigation:'+str(a),clean)

    def configure_account(self,a,values):
        if not a:
            raise ValueError('account')
        with self.db:
            self.put('filters:'+str(a),options(values))
            self.prune(a)

    def mark(self,changed,parts,append=None):
        self.db.executemany("""insert into revision values(?,?,1)
            on conflict(a,c) do update set v=v+1""",changed)
        self.db.executemany('delete from rollup where a=? and c=? and part=?',parts)
        if changed:
            # Preserve other accounts and a proven strictly older achievement prefix.
            self.db.execute("delete from summary where key not glob 'fast6:*' and key not glob 'overview:*'")
            for owner in {a for a,c in changed}:
                prefix=f'fast6:{owner}:'
                lower=(append or {}).get(owner,0)
                self.db.execute('delete from summary where key=? or (key glob ? and not '
                                '(key glob ? and cast(substr(key,?) as integer)<?))',
                                (f'overview:{owner}',prefix+'*',prefix+'score:*',len(prefix+'score:')+1,lower))

    def discard_tokens(self,a,c,t,k):
        # No message-level text is retained. Remove an affected day/type rather
        # than leave stale counts or guess which individual tokens disappeared.
        self.db.execute('delete from vocabulary where a=? and c=? and d=? and k=?',
                        (a,c,stamp(datetime.fromtimestamp(t).date()),k))

    def remove_messages(self,a,c,ids):
        if not a or not re.fullmatch('[ugc][1-9][0-9]{0,14}',c):
            raise ValueError('scope')
        changes=set()
        count=0
        with self.db:
            for mid in set(ids):
                if type(mid)!=int or not 0<mid<=MAX_ID:
                    raise ValueError('id')
                old=self.db.execute('select t,k from msg where a=? and c=? and id=?',(a,c,mid)).fetchone()
                self.db.execute('delete from filtered_edit where a=? and c=? and id=?',(a,c,mid))
                self.db.execute('insert or ignore into removed values(?,?,?,?)',(a,c,mid,int(time.time())))
                if old:
                    self.discard_tokens(a,c,*old)
                    self.db.execute('delete from msg where a=? and c=? and id=?',(a,c,mid))
                    changes.add((a,c,mid//BLOCK))
                    count+=1
            if count:
                self.mark([(a,c)],changes)
                self.db.execute('delete from chat where a=? and c=? and not exists(select 1 from msg where a=? and c=?)',(a,c,a,c))
        return count

    def add(self, rows, restore=False, checkpoints=None):
        if date.today()!=self.today:
            self.prune()
        db=self.db
        groups={}
        policies={}
        scopes={}
        enabled=set(self.get('textOptIn',[]))
        incomplete=set()
        blocked=set()
        enriched={}
        for row in rows:
            if not row:
                continue
            a,c,mid,t=row[:4]
            if a not in policies:
                cfg=self.filters(a)
                if not restore:
                    scopes[a]=self.get('collection:'+str(a),None)
                policies[a]=(cfg,self.cutoff(cfg['days']))
            if scopes.get(a) and not collected(scopes[a],row):
                continue
            cfg,cut=policies[a]
            if t<cut or (not restore and not cfg['collectHidden'] and
                         (c in cfg['exclude'] or row[5] in cfg['skip'] or row[13] in cfg['hide'])):
                incomplete.add(a)
                if restore or t<cut or not row[12]:
                    continue
                blocked.add(id(row))
            key=(a,c,mid//BLOCK)
            groups.setdefault(key,[]).append(row)
            if isinstance(row,EditedEvent) and hasattr(row,'details') and id(row) not in blocked:
                enriched.setdefault(key,[]).append(row)
        added=0
        append={}
        touched=set()
        changed=set()
        insert='insert or ignore into msg values(?,?,?,?,?,?,?,?,?,?,?,?,?)'
        with db:
            for owner in incomplete:
                self.put('incomplete:'+str(owner),True)
            for k,v in (checkpoints or {}).items():
                self.put(k,v)
            for key,items in groups.items():
                a,c,part=key
                deleted={r[0] for r in db.execute('select id from removed where a=? and c=? and id>=? and id<?',
                                                  (a,c,part*BLOCK,(part+1)*BLOCK))}
                if deleted:
                    items=[x for x in items if x[2] not in deleted]
                if not items:
                    continue
                guards=dict(db.execute('select id,edited from filtered_edit where a=? and c=? and id>=? and id<?',
                                       (a,c,part*BLOCK,(part+1)*BLOCK)))
                dirty=False
                meta_row=None
                # Bulk insert for the common path. Only previously edited rows need a second look.
                if not guards and not blocked and a not in enabled and not any(hasattr(x,'edited_at') for x in items):
                    meta_row=items[-1]
                    n=db.executemany(insert,(x[:13] for x in items)).rowcount
                    dirty=n>0
                    added+=n
                    pending=(x for x in items if x[12]) if n<len(items) and not restore else ()
                    bulk=True
                else:
                    pending=items
                    bulk=False
                for x in pending:
                    edit_time=getattr(x,'edited_at',0)
                    guarded=x[2] in guards
                    if guarded:
                        if edit_time<=guards[x[2]] or restore:
                            continue
                        del guards[x[2]]
                        db.execute('delete from filtered_edit where a=? and c=? and id=?',x[:3])
                    if id(x) in blocked:
                        old=db.execute('select t,k from msg where a=? and c=? and id=?',x[:3]).fetchone()
                        if old:
                            saved=db.execute('select edited from edit_clock where a=? and c=? and id=?',x[:3]).fetchone()
                            if saved and edit_time<=saved[0]:
                                continue
                            self.discard_tokens(a,c,*old)
                            db.execute('delete from msg where a=? and c=? and id=?',x[:3])
                            dirty=True
                        elif not guarded:
                            continue
                        guards[x[2]]=edit_time
                        db.execute('replace into filtered_edit values(?,?,?,?,?)',x[:4]+(edit_time,))
                        continue
                    new=not bulk and db.execute(insert,x[:13]).rowcount
                    if not new and x[12] and not restore:
                        saved=db.execute('select edited from edit_clock where a=? and c=? and id=?',x[:3]).fetchone()
                        if saved and edit_time<=saved[0]:
                            continue
                    meta_row=x
                    if edit_time and (new or not restore):
                        db.execute('replace into edit_clock values(?,?,?,?)',x[:3]+(edit_time,))
                    if new:
                        added+=1
                    elif x[12] and not restore:
                        old=db.execute('select * from msg where a=? and c=? and id=?',x[:3]).fetchone()
                        if old[5]=='sticker' and (old[5]!=x[5] or edit_time):
                            db.execute('update msg_extra set sticker=null,pack=null where a=? and c=? and id=?',x[:3])
                        if old==x[:13] and not (edit_time and a in enabled):
                            continue
                        self.discard_tokens(a,c,old[3],old[5])
                        db.execute('update msg set t=?,o=?,k=?,n=?,w=?,b=?,ms=?,r=?,f=?,e=? where a=? and c=? and id=?',x[3:13]+x[:3])
                    else:
                        continue
                    dirty=True
                    if len(x)==16 and a in enabled:
                        day=stamp(datetime.fromtimestamp(x[3]).date())
                        db.executemany("""insert into vocabulary values(?,?,?,?,?,?)
                            on conflict(a,c,d,k,token) do update set n=n+excluded.n""",
                            [(a,c,day,x[5],token,value) for token,value in x[-1].items()])
                if key in enriched:
                    # Fresh bulk insertion proves all versions match. Replays must
                    # still match the surviving ID, kind and edit clock.
                    write='insert into msg_extra '
                    if bulk and n==len(items) and not deleted:
                        write+='values(?,?,?,?,?,?,?)'
                        params=(x[:3]+x.details for x in enriched[key])
                    else:
                        write+='''select m.a,m.c,m.id,?,?,?,? from msg m left join edit_clock e using(a,c,id)
                          where m.a=? and m.c=? and m.id=? and m.k=? and m.e=? and coalesce(e.edited,0)=?'''
                        params=(x.details+x[:3]+(x[5],x[12],getattr(x,'edited_at',0)) for x in enriched[key])
                    db.executemany(write+''' on conflict(a,c,id) do update set
                         author=coalesce(excluded.author,author),sticker=coalesce(excluded.sticker,sticker),
                         pack=coalesce(excluded.pack,pack),reactions=coalesce(excluded.reactions,reactions)
                         where (excluded.author is not null and excluded.author is not author)
                            or (excluded.sticker is not null and excluded.sticker is not sticker)
                            or (excluded.pack is not null and excluded.pack is not pack)
                            or (excluded.reactions is not null and excluded.reactions is not reactions)''',params)
                if meta_row is None:
                    if dirty:
                        append[a]=0
                        changed.add((a,c))
                        touched.add(key)
                        db.execute('delete from chat where a=? and c=? and not exists(select 1 from msg where a=? and c=?)',(a,c,a,c))
                    continue
                cat,name=meta_row[13:15]
                meta=db.execute("""insert into chat values(?,?,?,?) on conflict(a,c) do update set
                    cat=excluded.cat,name=coalesce(nullif(excluded.name,''),chat.name)
                    where chat.cat!=excluded.cat or (excluded.name!='' and chat.name!=excluded.name)""",(a,c,cat,name))
                if dirty or meta.rowcount:
                    changed.add((a,c))
                    # An edit can move a timestamp backwards. Never extend across it.
                    lower=min(x[3] for x in items) if not meta.rowcount and not any(x[12] for x in items) else 0
                    append[a]=min(append.get(a,lower),lower)
                if dirty:
                    touched.add(key)
            self.mark(changed,touched,append)
        return added

    def forget(self,a,code=''):
        if not 0<a<10**15 or (code and not re.fullmatch('[ugc][1-9][0-9]{0,14}',code)):
            raise ValueError('scope')
        owner=str(a)
        db=self.db
        with db:
            clause=' where a=? and c=?' if code else ' where a=?'
            for table in ('msg','chat','revision','vocabulary','removed','rollup','edit_clock','filtered_edit'):
                db.execute('delete from '+table+clause,(a,code) if code else (a,))
            db.execute('delete from kv where k glob ? or k glob ?',
                       ('full:'+owner+':'+(code or '*'),'cursor:'+owner+':'+(code+':' if code else '')+'*'))
            db.execute('delete from kv where k glob ?',('slice:'+owner+':'+(code or '*')+':*',))
            db.execute('delete from kv where k glob ?',('meta:'+owner+':'+(code or '*')+':*',))
            if code:
                selection=self.get('collection:'+owner,None)
                if selection:
                    for k in ('include','omit'):
                        if code in selection[k]:
                            selection[k].remove(code)
                            if k=='include' and not selection[k]:
                                selection['depth']='new'
                                self.put('filters:'+owner,dict(self.filters(a),pause=True))
                    self.put('collection:'+owner,selection)
                groups=self.get('groups:'+owner,[])
                for group in groups:
                    group['members']=[k for k in group['members'] if k!=code]
                self.put('groups:'+owner,groups)
                self.put('pins:'+owner,[c for c in self.get('pins:'+owner,[]) if c!=code])
                self.put('notes:'+owner,[x for x in self.get('notes:'+owner,[]) if x.get('code')!=code])
                self.put('complete:'+owner,0)
                local=self.get('filters:'+owner,{})
                if local:
                    local['exclude']=[x for x in local.get('exclude',[]) if x!=code]
                    self.put('filters:'+owner,local)
                self.invalidate(a)
            else:
                for key in ('collection','basic','pins','notes','goals','complete','incomplete','epoch','filters','layout','navigation','templates','rules','model','inbox','welcome','importSpeed','appearance','groups','eras','achievementEgg','achievementPins','archiveCodes'):
                    db.execute('delete from kv where k=?',(key+':'+owner,))
                self.put('textOptIn',[x for x in self.get('textOptIn',[]) if x!=a])
                self.invalidate()

    def clear(self,a=None,start=0,end=0):
        with self.db:
            if a:
                self.db.execute('delete from filtered_edit where a=? and t>=? and t<?',(a,start,end))
                self.db.execute('delete from msg where a=? and t>=? and t<?',(a,start,end))
                self.db.execute('delete from vocabulary where a=? and d>=? and d<?',(a,stamp(datetime.fromtimestamp(start).date()),end))
                self.db.execute('delete from chat where a=? and not exists(select 1 from msg where a=chat.a and c=chat.c)',(a,))
            else:
                for table in ('msg','chat','legacy','kv','revision','vocabulary','removed','rollup','edit_clock','filtered_edit'):
                    self.db.execute('delete from '+table)
            if a:
                self.db.execute('delete from kv where k glob ?',('meta:'+str(a)+':*',))
                self.put('complete:'+str(a),0)
                self.db.execute('delete from kv where k glob ?',('cursor:'+str(a)+':*',))
                self.invalidate(a)
            else:
                self.put('epoch:*',time.time_ns())
                self.db.execute('delete from summary')
        if not a:
            self.configure({})
        self.db.execute('pragma wal_checkpoint(truncate)')

    def report(self,a,lo,hi,c='',media=False,compare=True):
        if hi<lo or lo<date(2013,1,1) or hi>date.today()+DAY*366:
            raise ValueError('range')
        key = json.dumps([a,str(lo),str(hi),c,media,compare,time.tzname,time.timezone,self.cfg])
        hit = None if getattr(self,"reader",False) else self.db.execute('select payload from summary where key=?',(key,)).fetchone()
        if hit:
            return json.loads(hit[0])
        days = (hi-lo).days+1
        start,end = stamp(lo),stamp(hi+DAY)
        params = [a,start,end]
        cond = ' where m.a=? and t>=? and t<?'
        if c:
            cond += ' and m.c=?'
            params.append(c)
        for column,items in [('cat',self.cfg['hide']),('k',self.cfg['skip']),('m.c',self.cfg['exclude'])]:
            if items:
                cond += ' and '+column+' not in ('+','.join('?'*len(items))+')'
                params.extend(items)
        if media:
            cond += " and k not in ('text','other')"
        scan=' not indexed' if not c and days>365 and not compare and not self.cfg['hide'] else ''
        source = ' from msg m'+scan+' join chat h using(a,c)'+cond
        db = self.db
        stats = dict(lo=str(lo),hi=str(hi),days=days,rows=[],types={},daily={},heat=[[0]*24 for _ in range(7)],
                     hours=[0]*24,week=[0]*7,months={},total=0,sent=0,chars=0,words=0,reply=0,fwd=0,edit=0,
                     people=0,personal=0,streak=0,prev=None)
        for row in db.execute("""select m.c,cat,name,sum(o),count(*),min(t),max(t),
            sum(k not in ('text','other')),count(distinct date(t,'unixepoch','localtime'))"""
            +source+' group by m.c order by count(*) desc,m.c',params):
            code,cat,name,s,n,first,last,files,active=row
            stats['rows'].append(dict(c=code,cat=cat,name=name or code,s=s,i=n-s,n=n,first=first,last=last,m=files,d=active))
            stats['total']+=n
            stats['sent']+=s
            if cat=='person':
                stats['people']+=1
                stats['personal']+=n
        for k,o,n,b,ms,nbytes,ntimes,chars,words,r,f,e in db.execute(
            'select k,o,count(*),sum(b),sum(ms),count(b),count(ms),sum(n),sum(w),sum(r),sum(f),sum(e)'
            +source+' group by k,o',params):
            v=stats['types'].setdefault(k,dict(s=0,i=0,n=0,bs=0,bi=0,ms=0,known=0,timed=0,length=0))
            v['s' if o else 'i']=n
            v['n']+=n
            v['bs' if o else 'bi']=b or 0
            v['ms']+=ms or 0
            v['known']+=nbytes
            v['timed']+=ntimes
            v['length']+=chars
            for field,value in zip(('chars','words','reply','fwd','edit'),(chars*o,words*o,r,f,e)):
                stats[field]+=value
        months=Counter()
        last=None
        run=0
        for slot,n,s in db.execute("select strftime('%Y-%m-%d %H',t,'unixepoch','localtime'),count(*),sum(o)"
                                    +source+' group by 1 order by 1',params):
            d,h=slot[:10],int(slot[-2:])
            dt=date.fromisoformat(d)
            wd=dt.weekday()
            if dt!=last:
                run=run+1 if last and dt==last+DAY else 1
                stats['streak']=max(stats['streak'],run)
                last=dt
            months[d[:7]]+=n
            pair=stats['daily'].setdefault(d,[0,0])
            pair[0]+=s
            pair[1]+=n-s
            stats['hours'][h]+=n
            stats['week'][wd]+=n
            stats['heat'][wd][h]+=n
        stats['months']=dict(months)
        if compare:
            before=[a,stamp(lo-DAY*days),start,*params[3:]]
            prev={code:[n,s] for code,n,s in db.execute('select m.c,count(*),sum(o)'+source+' group by m.c',before)}
            if prev:
                stats['prev']=dict(total=sum(x[0] for x in prev.values()),sent=sum(x[1] for x in prev.values()),
                    chats=len(prev),people=db.execute("select count(distinct m.c)"+source+" and cat='person'",before).fetchone()[0])
                for row in stats['rows']:
                    row['prev']=prev.get(row['c'])
        if getattr(self,'reader',False):
            return stats
        with db:
            db.execute("delete from summary where key not glob 'fast6:*' and key not glob 'overview:*' and rowid not in (select rowid from summary order by rowid desc limit 3)")
            db.execute('replace into summary values(?,?)',(key,json.dumps(stats,ensure_ascii=False)))
        return stats

    def legacy(self, data):
        daily=data['daily']
        if isinstance(daily,str):
            daily=json.loads(daily)
        count=0
        with self.db:
            for day,slots in daily.items():
                if stamp(date.fromisoformat(day))<self.cut:
                    continue
                for slot,v in slots.items():
                    hours=list(map(int,v['hours']))
                    if len(hours)!=24 or min(hours)<0:
                        raise ValueError('hours')
                    self.db.execute('replace into legacy values(?,?,?,?,?,?)',
                        (str(date.fromisoformat(day)),str(int(slot)),int(v['incoming']),int(v['outgoing']),int(v['attempts']),json.dumps(hours)))
                    count+=1
        return count



def collection(v):
    mode=v.get('mode','full')
    depth=v.get('depth','all')
    cats=v.get('cats',list(CATEGORIES))
    if mode not in ('full','personal','select') or depth not in ('all','range','new'):
        raise ValueError('mode')
    if not isinstance(cats,list) or not cats or any(k not in CATEGORIES for k in cats):
        raise ValueError('categories')
    result=dict(mode=mode,depth=depth,cats=cats,extra=v.get('extra',True) is True)
    for k in ('include','omit'):
        codes=v.get(k,[])
        if not isinstance(codes,list) or len(codes)>5000 or any(not re.fullmatch('[ugc][1-9][0-9]{0,14}',c) for c in codes):
            raise ValueError('chats')
        result[k]=sorted(set(codes))
    if depth=='range':
        lo,hi=map(date.fromisoformat,(v['lo'],v['hi']))
        if not date(2013,1,1)<=lo<=hi<=date.today():
            raise ValueError('date')
        result.update(lo=str(lo),hi=str(hi),start=stamp(lo),end=stamp(hi+DAY))
    return result


def accepts_chat(policy,c,cat):
    if policy['mode']=='personal':
        return cat!='channel'
    return policy['mode']=='full' or (cat in policy['cats'] and c not in policy['omit']
        and (not policy['include'] or c in policy['include']))


def collected(policy,row,history=False):
    if not row or not accepts_chat(policy,row[1],row[13]):
        return
    if history and policy['depth']=='new':
        return
    if policy['depth']=='range' and not policy['start']<=row[3]<policy['end']:
        return
    if policy['mode']=='personal' and row[13]=='group' and not row[4]:
        return
    if policy['mode']=='select' and not policy['extra'] and hasattr(row,'details'):
        del row.details
    return row


def position_key(a,c,cat,policy):
    scope='own' if policy['mode']=='personal' and cat=='group' else 'all'
    if policy['depth']=='range':
        scope+='-%d-%d'%(policy['start'],policy['end'])
    if policy['mode']=='select' and not policy['extra']:
        scope+='-basic'
    return ('full:'+str(a)+':'+c if scope=='all' else 'slice:'+str(a)+':'+c+':'+scope)


def forecast(samples,now,scanned,resume,left,ready):
    recent=[]
    for pair in reversed(samples):
        if pair[0]<max(resume,now-180):
            break
        recent.append(pair)
    if len(recent)<2:
        return 0,None
    elapsed=now-recent[-1][0]
    speed=(scanned-recent[-1][1])/max(1,elapsed)
    if not ready or len(recent)<6 or elapsed<15 or now-recent[0][0]>30 or not left or speed<=0:
        return speed,None
    seconds=left/speed
    unit=10 if seconds<300 else 60 if seconds<3600 else 300
    return speed,max(unit,round(seconds/unit)*unit)


def import_progress(status,remaining,unknown,active,pending):
    scanned=status['scanned']
    done=status['stage']=='finished' and status['complete']==status['total'] and not pending
    reliable=(status['stage']!='dialogs' and not status['partial'] and not status['failed']
              and not unknown and not active.difference(remaining))
    left=sum(remaining.values()) if reliable else None
    if left==0 and not done:
        left=None
    estimate=scanned+left if left is not None else None
    percent=None
    if estimate:
        percent=100 if done and not left else min(99.9,1000*scanned//estimate/10)
    return dict(remaining=left,estimate=estimate,percent=percent,pending=pending,
                skipped=max(0,scanned-status['added']-pending))
