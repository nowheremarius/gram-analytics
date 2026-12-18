from hashlib import sha256
from collections import OrderedDict
from core import *
from details import *
from blocks import *
from health import *
from journal import *
from social import *
from model import *


def conversation_report(db,source,params,period_end,settings=None,detail=False,weights=None):
    policy=rules(settings or {})
    # A session requires two messages. An initiation needs a known preceding event.
    contacts={}
    sql="select m.c,t,o,k,ms"+source+" and cat='person' order by m.c,t,m.id"
    last_code=None
    for code,t,out,k,ms in db.execute(sql,params):
        local=datetime.fromtimestamp(t)
        day=local.date()
        month=str(day)[:7]
        if code!=last_code:
            if last_code:
                turns.finish(info)
            history=ScoreHistory(period_end,weights) if detail and weights else None
            turns=TurnStats(detail)
            last_code=code
            info=contacts[code]=dict(months={},starts=[0,0],voices=[0,0],voiceKnown=0,voiceCount=0,
                 night=0,returns=0,lastReturn=0,pause=0,streak=0,record=0,recordDay='',sessions=0,
                 longest=0,longAt=0,duration=0,most=0,mostAt=0)
            last=None
            previous_day=None
            streak=0
        if history:
            history.before(day,turns,info)
            history.add(day,out)
        counts=info['months'].setdefault(month,[0,0])
        counts[out]+=1
        if k=='voice':
            info['voiceCount']+=1
            if ms:
                info['voiceKnown']+=1
                info['voices'][out]+=ms
        if (local.hour-policy['nightStart'])%24 < (policy['nightEnd']-policy['nightStart'])%24:
            info['night']+=1
        if day!=previous_day:
            streak=streak+1 if previous_day and (day-previous_day).days==1 else 1
            info['streak']=max(info['streak'],streak)
            previous_day=day
            today=0
        today+=1
        if today>info['record']:
            info.update(record=today,recordDay=str(day))
        gap=t-last if last is not None else None
        if gap is not None and gap>=policy['breakHours']*3600:
            info['starts'][out]+=1
        if gap is not None and gap>=30*86400:
            info['returns']+=1
            info.update(lastReturn=t,pause=gap//86400)
        if gap is None or gap>policy['gap']*60:
            start=t
            size=1
        else:
            size+=1
            info['sessions']+=int(size==2)
            info['duration']+=gap
            if not info['longAt'] or t-start>info['longest']:
                info.update(longest=t-start,longAt=start)
            if size>info['most']:
                info.update(most=size,mostAt=start)
        turns.add(local,out,gap,size==1,size,start,t)
        last=t
        info['silent']=max(0,(period_end-day).days)
    if last_code:
        if history:
            history.finish(turns,info)
        turns.finish(info)
    return contacts


def milestones(daily):
    result=[]
    running=0
    limits=iter([1,100,1000,5000,10000,25000,50000,100000,250000,500000,1000000,2000000,5000000,10000000])
    goal=next(limits)
    for d,pair in sorted(daily.items()):
        running+=pair[0]
        while goal and running>=goal:
            result.append([goal,d])
            goal=next(limits,None)
    return result


def extended_report(st,data,a,lo,hi,code,page):
    params=[a,stamp(lo),stamp(hi+DAY)]
    source=' from msg m join chat h using(a,c) where m.a=? and t>=? and t<?'
    for col,items in [('cat',st.cfg['hide']),('k',st.cfg['skip']),('m.c',st.cfg['exclude'])]:
        if items:
            source+=' and '+col+' not in ('+','.join(['?']*len(items))+')'
            params.extend(items)
    if code:
        source+=' and m.c=?'
        params.append(code)
    more={}
    if (page in ('Relationships','Records','Reports','DNA') and not code) or (code and data['people']):
        model=model_settings(st.get('model:'+str(a),{}))
        more['social']={} if 'person' in st.cfg['hide'] else conversation_report(st.db,
            source+" and m.c in (select c from chat where a=? and cat='person')",[*params,a],min(hi,date.today()),st.get('rules:'+str(a),{}),bool(code),model['weights'] if model['enabled'] else None)
    if page in ('Timeline','Race') and not code:
        ranks={}
        sql="select m.c,strftime('%Y-%m',t,'unixepoch','localtime'),count(*),sum(o)"+source+" and cat='person' group by 1,2 order by 2,3 desc,1"
        for ident,month,n,s in st.db.execute(sql,params):
            ranks.setdefault(month,[]).append([ident,n,s])
        more['ranks']=ranks
    if page in ('Records','Timeline','Milestones'):
        more['milestones']=locate_goals(st.db,data['daily'],source,params)
    return more

def locate_goals(db,daily,source,params):
    goals=milestones(daily)
    if not goals:
        return []
    before={}
    count=0
    for d,pair in sorted(daily.items()):
        before[d]=count
        count+=pair[0]
    result=[]
    for n,d in goals:
        day=date.fromisoformat(d)
        args=[params[0],stamp(day),stamp(day+DAY),*params[3:],n-before[d]-1]
        row=db.execute('select m.c,m.id,name,t,k'+source+
                       ' and o=1 order by t,m.id,m.c limit 1 offset ?',args).fetchone()
        if row:
            result.append([n,d,*row])
    return result


def conversation_start(db,a):
    # A channel can expose posts published years before the account existed.
    # One indexed lookup per conversation keeps the full channel archive intact.
    return db.execute('''select min((select m.t from msg m where m.a=h.a and m.c=h.c
                          order by m.t limit 1)) from chat h
                          where h.a=? and h.cat!='channel' ''',(a,)).fetchone()[0]


def totals_match(data, stored, excluded):
    displayed = data['total']
    daily = sum(map(sum, data['daily'].values()))
    by_type = sum(item['n'] for item in data['types'].values())
    return stored == displayed + excluded and displayed == daily == by_type


class ViewCache(OrderedDict):
    # Limit serialized payload in addition to the 12-view working set. The
    # expanded Python objects cost more than their JSON representation.
    limit = 8 * 1024 * 1024

    def get(self, key, default=None):
        if key in self:
            self.move_to_end(key)
        return super().get(key, default)

    def __init__(self):
        super().__init__()
        self.sizes = {}

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self.move_to_end(key)
        self.resize(key)

    def __delitem__(self, key):
        self.sizes.pop(key, None)
        super().__delitem__(key)

    def clear(self):
        self.sizes.clear()
        super().clear()

    def pop(self, key):
        self.sizes.pop(key, None)
        return super().pop(key)

    def resize(self, key):
        if key not in self:
            return
        size = len(json.dumps(self[key], default=str, separators=(',', ':')))
        self.sizes[key] = size + len(str(key))*2
        if self.sizes[key] > self.limit:
            del self[key]
        while len(self)>12 or sum(self.sizes.values()) > self.limit:
            del self[next(iter(self))]


def overview_token(db, key, lo):
    schema = db.execute('pragma user_version').fetchone()[0]
    return sha256(repr(('beta3', schema, FORMAT, key, lo)).encode()).hexdigest()


def load_overview(db, account, token):
    row = db.execute('select payload from summary where key=? and length(payload)<=524288',
                     ('overview:'+str(account),)).fetchone()
    if row:
        try:
            saved, checksum, payload = json.loads(row[0])
            if saved == token and sha256(payload.encode()).hexdigest() == checksum:
                data = json.loads(payload)
                if totals_match(data, data['total'], 0):
                    return data
        except (TypeError, ValueError, KeyError, AttributeError):
            return None


def save_overview(st, account, token, data, epoch, revisions):
    db = getattr(st, 'publisher', None)
    if db is None or not data['total'] or len(data['rows'])>3000:
        return
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    body = json.dumps([token, sha256(payload.encode()).hexdigest(), payload], ensure_ascii=False)
    if len(body.encode())>524288:
        return
    try:
        with db:
            db.execute('begin immediate')
            current = tuple(json.loads(row[0]) if row else 0 for row in
                            (db.execute('select v from kv where k=?',(k,)).fetchone()
                             for k in ('epoch:*', 'epoch:'+str(account))))
            if current != epoch or dict(db.execute('select c,v from revision where a=?',(account,))) != revisions:
                return
            db.execute('replace into summary values(?,?)', ('overview:'+str(account),body))
            db.execute("delete from summary where key glob 'overview:*' and rowid not in "
                       "(select rowid from summary where key glob 'overview:*' order by rowid desc limit 4)")
    except sqlite3.OperationalError:
        # Optional cache. Import can hold the writer lock.
        return


def view_snapshot(st,q,cache):
    # A short WAL read transaction supplies a consistent snapshot without blocking import.
    a=q['a']
    db=st.db
    page=q['page']
    if page=='Compare' and not q.get('c'):
        out=view_snapshot(st,dict(q,page='DNA'),cache)
        if q.get('other'):
            prior=view_snapshot(st,dict(q,page='DNA',lo=q['other'][0],hi=q['other'][1],fresh=False),cache)
            out['comparison']=dict(data=prior['data'],social=prior['extra'].get('social',{}))
        return out
    if page=='Museum' and not q.get('c'):
        out=view_snapshot(st,dict(q,page='Timeline'),cache)
        marks=st.get('eras:'+str(out['a']),[])
        out['eras']=eras(out['data'],out['extra'].get('ranks',{}),[] if q.get('private') else marks)
        out['manual']=bool(marks) and not q.get('private')
        if not q.get('private'):
            out['journal']['notes']=st.get('notes:'+str(out['a']),[])
        return out
    code=q.get('c','')
    scope=q.get('scope','')
    if scope not in CATEGORIES:
        scope=''
    cfg=st.selected_filters(a,q.get('group'))
    st.cfg=dict(cfg)
    if scope:
        st.cfg['hide']=[k for k in CATEGORIES if k!=scope or k in cfg['hide']]
    accounts=sorted({x[0] for x in db.execute('select distinct a from chat')}|({q['active']} if q['active'] else set()))
    if a and a not in accounts:
        raise ValueError('account')
    hi=date.fromisoformat(q['hi']) if q.get('hi') else date.today()
    lo=date.fromisoformat(q['lo']) if q.get('lo') else None
    if not lo and page!='Settings':
        first=conversation_start(db,a) if not code and scope!='channel' else None
        if first is None:
            first=db.execute('select min(t) from msg where a=?',(a,)).fetchone()[0]
        lo=min(hi,datetime.fromtimestamp(first).date()) if first else hi
    lo=lo or hi
    if lo>hi or lo.year<2013 or hi>date.today()+366*DAY:
        raise ValueError('date')
    now=time.time()
    epoch=(st.get('epoch:*',0),st.get('epoch:'+str(a),0))
    rev=dict(db.execute('select c,v from revision where a=?',(a,)))
    policy=rules(st.get('rules:'+str(a),{}))
    model_key=json.dumps(st.get('model:'+str(a),{})) if code else ''
    signature=(epoch,model_key,tuple(policy.values()),rev.get(code,0) if code else tuple(sorted(rev.items())))
    key=(a,q.get('lo') or '',hi,code,scope,page=='Media',json.dumps(cfg),zone_key(),signature)
    if q.get('fresh'):
        cache.clear()
        st.fragments={}
    entry=None if page=='Settings' else cache.get(key)
    token=None
    if (not entry and page=='Overview' and not any(q.get(k) for k in
            ('private','group','lo','c','scope','syncing')) and hi==date.today()):
        token=overview_token(db,key,lo)
        saved=None if q.get('fresh') else load_overview(db,a,token)
        if saved is not None:
            # Only the numeric view is reused. Re-read settings, checkpoints,
            # coverage and job state from this transaction on every request.
            st.from_disk=True
            entry=(now,saved,{})
            cache[key]=entry
    if not entry or now-entry[0]>900:
        initial={}
        if not code and not q.get('lo') and page!='Settings':
            bundle=('bundle',a,hi,lo,json.dumps(cfg),zone_key(),signature)
            pack=cache.get(bundle)
            if not pack or now-pack[0]>900:
                for old in list(cache):
                    if old[0]=='bundle' and old!=bundle and old[1]==a:
                        del cache[old]
                if len(cache)>=12:
                    cache.pop(next(iter(cache)))
                parts_key=(a,hi,epoch,tuple(cfg['skip']),zone_key())
                if getattr(st,'parts_key',None)!=parts_key:
                    st.parts_key=parts_key
                    st.fragments={}
                pack=(now,*build_buckets(st,a,lo,hi,cfg,rev),lo)
                cache[bundle]=pack
            now,blocks,ranks,lo=pack
            data=merge_buckets(blocks,lo,hi,scope,page=='Media')
            initial['ranks']=ranks if scope in ('','person') else {}
        elif page=='Settings':
            data=dict(lo=str(lo),hi=str(hi),total=0,rows=[])
        else:
            data=st.report(a,lo,hi,code,page=='Media',bool(q.get('lo')))
        if not q.get('lo') and page!='Settings':
            first=min(data['daily'],default=str(hi))
            data.update(lo=first,days=(hi-date.fromisoformat(first)).days+1)
        if token:
            save_overview(st,a,token,data,epoch,rev)
        entry=(now,data,initial)
        if page!='Settings':
            if len(cache)>=12:
                cache.pop(next(iter(cache)))
            cache[key]=entry
    cached,data,parts=entry
    lo=date.fromisoformat(data['lo'])
    if (page=='Reports' and lo.year>2013 and not code and 'yearBefore' not in parts
            and lo.month==1 and lo.day==1 and hi==date(lo.year,12,31)):
        parts['yearBefore']=st.report(a,date(lo.year-1,1,1),date(lo.year-1,12,31),compare=False)['total']
    if page=='Reports':
        data=dict(data,yearBefore=parts.get('yearBefore'))
    wanted=[]
    if (code and data.get('people')) or page in ('Relationships','Reports','Records','DNA'):
        wanted.append('social')
    if not code and page in ('Race','Timeline'):
        wanted.append('ranks')
    if not code and page in ('Timeline','Records'):
        wanted.append('milestones')
    if any(k not in parts for k in wanted):
        if page=='Timeline' and 'ranks' in parts:
            parts.update(extended_report(st,data,a,lo,hi,code,'Milestones'))
        else:
            parts.update(extended_report(st,data,a,lo,hi,code,page))
        if isinstance(cache,ViewCache):
            cache.resize(key)
    model=model_settings(st.get('model:'+str(a),{}))
    if code and model['enabled'] and code in parts.get('social',{}):
        model['history']=parts['social'][code].get('scoreHistory',[])
        model['result']=relationship(data,parts['social'][code],model['weights'])
    lexicon=dict(enabled=a in st.get('textOptIn',[]))
    if q.get('private'):
        lexicon['enabled']=False
    if lexicon['enabled'] and (page=='Messages' or code):
        included={r['c'] for r in data['rows']}
        totals=Counter()
        emoji={}
        for peer,kind,token,month,n in db.execute(
                "select c,k,token,strftime('%Y-%m',d,'unixepoch','localtime'),sum(n) from vocabulary where a=? and d>=? and d<? group by 1,2,3,4",
                (a,stamp(lo),stamp(hi+DAY))):
            if peer in included and kind not in cfg['skip'] and (page!='Media' or kind in MEDIA):
                totals[token]+=n
                if token in EMOJI or token=='@sample':
                    emoji.setdefault(month,Counter())[token]+=n
        lexicon['emoji']=[]
        for month,counts in sorted(emoji.items()):
            samples=counts.pop('@sample',0)
            lexicon['emoji'].append(dict(month=month,samples=samples,n=sum(counts.values()),top=counts.most_common(3)))
        lexicon.update(samples=totals.pop('@sample',0),tokens=totals.most_common())
    extras=journal(st,a,data,page)
    if page=='Calendar':
        if 'anomalies' not in parts:
            parts['anomalies']=anomalies(data)
            if isinstance(cache, ViewCache):
                cache.resize(key)
        extras['anomalies']=parts['anomalies']
    if page=='Pulse' and not code:
        nowdt=datetime.now()
        hour=int(nowdt.replace(minute=0,second=0,microsecond=0).timestamp())
        today=stamp(nowdt.date())
        start=stamp(nowdt.date()-DAY*nowdt.weekday())
        bounds=(hour,today,start)
        token=(signature,bounds,scope,json.dumps(cfg),a)
        if getattr(st,'pulse_key',None)!=token:
            filters,values=[],[a,start]
            for field,items in [('cat',st.cfg['hide']),('k',cfg['skip']),('m.c',cfg['exclude'])]:
                if items:
                    filters.append(' and '+field+' not in ('+','.join('?'*len(items))+')')
                    values.extend(items)
            query="select m.c,o,t>=?,t>=?,count(*) from msg m join chat h using(a,c) where m.a=? and t>=?"+''.join(filters)+" group by 1,2,3,4"
            counts=[[0,0,set()] for _ in bounds]
            for peer,outgoing,thisHour,thisDay,count in db.execute(query,[hour,today,*values]):
                for i,yes in enumerate((thisHour,thisDay,True)):
                    if yes:
                        counts[i][outgoing]+=count
                        counts[i][2].add(peer)
            st.pulse=[[inc,sent,len(chats)] for inc,sent,chats in counts]
            st.pulse_key=token
        extras['pulse']=st.pulse
    owner=':'+str(a)
    prefs={k.split(':')[0]:json.loads(v) for k,v in db.execute(
        'select k,v from kv where k in (?,?,?)',tuple(k+owner for k in ('collection','basic','welcome')))}
    setup=prefs.get('collection')
    quality=coverage(st,a,code,scope,cfg,setup or {})
    info=diagnostics(st,a,q.get('verify',False)) if page=='Diagnostics' else None
    if info:
        info.update(rebuilt=getattr(st,'rebuilt',0),hits=getattr(st,'hits',0),cache=len(cache),fragments=len(getattr(st,'fragments',{})))
        if q.get('verify') and not code:
            # Count excluded rows independently so a broken aggregate cannot cancel itself.
            raw, ranks = build_buckets(st, a, lo, hi, st.cfg)
            expected = merge_buckets(raw, lo, hi, scope, False)
            conditions = ['t < ?', 't >= ?']
            args = [a, stamp(lo), stamp(hi + DAY)]
            for field, items in [('cat', st.cfg['hide']), ('m.c', cfg['exclude']), ('k', cfg['skip'])]:
                if items:
                    conditions.append(field + ' in (' + ','.join('?' * len(items)) + ')')
                    args.extend(items)
            excluded = db.execute(
                'select count(*) from msg m join chat using(a,c) where a=? and (' +
                ' or '.join(conditions) + ')', args).fetchone()[0]
            actual = dict(data, prev=None, rows=[
                {k:v for k,v in row.items() if k!='prev'} for row in data['rows']])
            info['excluded'] = excluded
            info['consistent'] = (
                all(expected[k] == value for k, value in actual.items())
                and ('ranks' not in parts or parts['ranks'] == ranks)
                and totals_match(data, info['messages'], excluded)
            )
    details=None
    if not q.get('private') and (page=='Messages' or code) and data['rows']:
        excluded=list(cfg['skip'])
        if page=='Media':
            excluded.extend(k for k in KINDS if k not in MEDIA)
        where=' and m.k not in ('+','.join('?'*len(excluded))+')' if excluded else ''
        token=(db.total_changes,db.execute('pragma data_version').fetchone()[0])
        if parts.get('metadata_token')!=token:
            parts['metadata']=message_details(db,a,dict(rows=data['rows'],start=stamp(lo),end=stamp(hi+DAY),excluded=excluded,where=where))
            parts['metadata_token']=token
            if isinstance(cache,ViewCache):
                cache.resize(key)
        details=parts['metadata']
    templates=st.get('templates:'+str(a),[]) if page=='Reports' and not q.get('private') else []
    metaResume=bool(code and not q.get('private') and st.get(metadata_key(a,code,lo,hi)))
    has_cursor=bool(db.execute('select 1 from kv where k glob ? or k glob ? limit 1',
                               ('full'+owner+':*','slice'+owner+':*')).fetchone())
    existing=bool(setup or prefs.get('welcome') or has_cursor or rev or
                  db.execute('select 1 from chat where a=? limit 1',(a,)).fetchone() or
                  db.execute('select 1 from kv where k in (?,?)',('filters'+owner,'appearance'+owner)).fetchone())
    return dict(firstSetup=not existing and not setup,basic=prefs.get('basic',not existing),collectionMode=collection({}) if q.get('private') else setup or collection({}),metaResume=metaResume,templates=templates,details=details,groups=[] if q.get('private') else st.get('groups:'+str(a),[]),inbox=st.get('inbox:'+str(a),dict(items=[])),welcome=prefs.get('welcome',False),
                navigation=st.get('navigation:'+str(a)),layout=st.get('layout:'+str(a)),lexicon=lexicon,model=model,policy=policy,attention=attention(data['rows']) if page=='DNA' else None,journal=extras,health=info,quality=quality,data=data,extra={k:parts[k] for k in wanted if k in parts},a=a,accounts=accounts,
                cfg=cfg,pins=st.get('pins:'+str(a),[]),style=st.get('appearance:'+str(a),st.get('appearance',{})),stamp=int(cached*1000),mode=st.get('importSpeed:'+str(a),st.get('importSpeed','auto')),
                hasCursor=has_cursor,
                chats=list(db.execute('select c,cat,name from chat where a=? order by name',(a,))) if page=='Settings' else [],
                legacy=list(db.execute('select d,slot,inc,sent,attempts from legacy order by d desc')) if page=='Settings' else [])

def empty_bucket():
    return dict(rows=[],types={},daily={},heat=[[0]*24 for _ in range(7)],hours=[0]*24,week=[0]*7,
                months={},total=0,sent=0,chars=0,words=0,reply=0,fwd=0,edit=0,people=0,personal=0,streak=0,prev=None)


def build_buckets(st,a,lo,hi,cfg,rev=None):
    # Read each row once. Accumulate category / media buckets, without retaining messages.
    db=st.db
    peers={c:(cat,name or c) for c,cat,name in db.execute('select c,cat,name from chat where a=?',(a,))
           if cat not in cfg['hide'] and c not in cfg['exclude']}
    skip=set(cfg['skip'])
    # Reuse local calendar conversion across dialogs in this scan only.
    calendar = {}
    def compute(*args):
        return dialog_buckets(*args, calendar=calendar)

    blocks={}
    ranks={}
    begin,end=stamp(lo),stamp(hi+DAY)
    # For all-time scans use clustered (account, dialog, id) order.
    # Unary + on t avoids a secondary timestamp index and temporary sorting.
    if rev is not None and hi==date.today():
        latest=db.execute('select max(t) from msg where a=?',(a,)).fetchone()[0]
        st.partial_end=end if latest and latest>=end else 0
    bounds=' and +t>=? and +t<? order by id' if hi>=date.today() else ' and t>=? and t<?'
    for code,(cat,name) in peers.items():
        if cat not in blocks:
            blocks[cat]=[empty_bucket(),empty_bucket()]
        # Reuse only a matching dialog revision within the same account, date and filters.
        token=(rev.get(code,0),cat,name,begin if cat=="channel" else None) if rev is not None else None
        hit=st.fragments.get(code) if token else None
        if hit and hit[0]==token:
            _,pair,monthly=hit
            st.fragments[code]=st.fragments.pop(code)
        else:
            if token and hi==date.today() and not getattr(st,'verify_raw',False):
                pair,monthly=partitioned(st,a,code,cat,name,begin,end,skip,token[0],empty_bucket,compute,accumulate)
            else:
                pair,monthly=compute(db,a,code,cat,name,begin,end,bounds,skip)
            if token:
                st.fragments[code]=(token,pair,monthly)
        for month,(inc,out) in monthly.items():
            ranks.setdefault(month,[]).append([code,inc+out,out])
        for dest,part in zip(blocks[cat],pair):
            if part['rows']:
                accumulate(dest,part)
    if rev is not None:
        # Bound retained work by number of dialogs and occupied calendar cells.
        cells=0
        for key in reversed(list(st.fragments)):
            _,pair,_=st.fragments[key]
            cells+=160+sum(len(b['daily']) for b in pair)
            if key not in peers or cells>275000:
                del st.fragments[key]
    for rows in ranks.values():
        rows.sort(key=lambda r:(-r[1],r[0]))
    return blocks,ranks


def merge_buckets(blocks,lo,hi,scope,media):
    data=empty_bucket()
    data.update(lo=str(lo),hi=str(hi),days=(hi-lo).days+1)
    for cat,pair in blocks.items():
        if scope and scope!=cat:
            continue
        block=pair[int(media)]
        accumulate(data,block)
    data['rows'].sort(key=lambda row:(-row['n'],row['c']))
    for row in data['rows']:
        data['total']+=row['n']
        data['sent']+=row['s']
        if row['cat']=='person':
            data['personal']+=row['n']
            data['people']+=1
    data['daily']=dict(sorted(data['daily'].items()))
    prev=None
    run=0
    for d,values in data['daily'].items():
        dt=date.fromisoformat(d)
        run=run+1 if prev and dt-prev==DAY else 1
        prev=dt
        data['streak']=max(data['streak'],run)
        data['months'][d[:7]]=data['months'].get(d[:7],0)+sum(values)
    data['types']=dict(sorted(data['types'].items()))
    data['weeks']={}
    data['years']={}
    for d,values in data['daily'].items():
        dt=date.fromisoformat(d)
        for series,key in ((data['weeks'],str(dt-DAY*dt.weekday())),(data['years'],d[:4])):
            series[key]=series.get(key,0)+sum(values)
    return data


def dialog_buckets(db,a,code,cat,name,begin,end,bounds,skip,limits=(),calendar=None):
    both,media=empty_bucket(),empty_bucket()
    counts=[0,0]
    files=[0,0]
    first=mf=end
    last=ml=0
    monthly={}
    kinds={}
    hour_cache=-1
    personal=cat=='person'
    for t,o,k,n,w,b,ms,r,f,e in db.execute(
            'select t,o,k,n,w,b,ms,r,f,e from msg where a=? and c=?'+bounds,
            (a,code,begin,end,*limits)):
        if k in skip:
            continue
        hour=t//3600
        if hour_cache!=hour:
            slot = calendar.get(hour) if calendar is not None else None
            if slot is None:
                dt = datetime.fromtimestamp(t)
                d,h,wd = str(dt.date()),dt.hour,dt.weekday()
                # Fractional offsets can cross a date boundary inside one UTC hour.
                hour_cache = hour if dt.minute*60+dt.second == t%3600 else -1
                if hour_cache == hour and calendar is not None and len(calendar)<16384:
                    calendar[hour]=(d,h,wd)
            else:
                d,h,wd=slot
                hour_cache=hour
            day=both['daily'].setdefault(d,[0,0])
            media_day=None
            heat=both['heat'][wd]
            file_heat=media['heat'][wd]
            if personal:
                month=monthly.setdefault(d[:7],[0,0])
        counts[o]+=1
        if t<first:first=t
        if t>last:last=t
        day[1-o]+=1
        heat[h]+=1
        if personal:
            month[o]+=1
        if k not in ('text','other'):
            files[o]+=1
            if t<mf:mf=t
            if t>ml:ml=t
            file_heat[h]+=1
            if media_day is None:
                media_day=media['daily'].setdefault(d,[0,0])
            media_day[1-o]+=1
        if k not in kinds:
            kinds[k]=[0]*14
        v=kinds[k]
        v[1-o]+=1
        v[2]+=1
        v[8]+=n
        v[11]+=r
        v[12]+=f
        v[13]+=e
        if o:
            v[9]+=n
            v[10]+=w
        if b is not None:
            v[4-o]+=b
            v[6]+=1
        if ms is not None:
            v[5]+=ms
            v[7]+=1
    fields=('s','i','n','bs','bi','ms','known','timed','length')
    for block,nums,t0,t1 in ((both,counts,first,last),(media,files,mf,ml)):
        if not sum(nums):
            continue
        block['week']=list(map(sum,block['heat']))
        block['hours']=list(map(sum,zip(*block['heat'])))
        block['rows'].append(dict(c=code,cat=cat,name=name,s=nums[1],i=nums[0],n=sum(nums),first=t0,last=t1,m=sum(files),d=len(block['daily'])))
        for k,v in kinds.items():
            if block is media and k in ('text','other'):
                continue
            block['types'][k]=dict(zip(fields,v))
            for idx,field in enumerate(('chars','words','reply','fwd','edit'),9):
                block[field]+=v[idx]
    return (both,media),monthly


def accumulate(data,block):
    data['rows'].extend(block['rows'])
    for key in ('chars','words','reply','fwd','edit'):
        data[key]+=block[key]
    for k,v in block['types'].items():
        data['types'].setdefault(k,Counter()).update(v)
    for key in ('hours','week'):
        data[key]=[x+y for x,y in zip(data[key],block[key])]
    for i,row in enumerate(block['heat']):
        data['heat'][i]=[x+y for x,y in zip(data['heat'][i],row)]
    for day,(s,n) in block['daily'].items():
        pair=data['daily'].setdefault(day,[0,0])
        pair[0]+=s
        pair[1]+=n
