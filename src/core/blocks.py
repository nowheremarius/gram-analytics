from core import *
import zlib

FORMAT=2


def zone_key():
    return (time.tzname,time.timezone,time.altzone,time.daylight)


def persist_block(st,key,tag,body,revision,epoch):
    # A reader never upgrades its WAL snapshot to a write transaction. A short
    # independent writer checks for a concurrent import before publishing a block.
    target=getattr(st,'publisher',None)
    if target is None:
        if getattr(st,'reader',False) or st.db.in_transaction:
            return
        target=st.db
    a,c,part=key
    try:
        with target:
            target.execute('begin immediate')
            v=target.execute('select v from revision where a=? and c=?',(a,c)).fetchone()
            epochs=tuple(json.loads(x[0]) if x else 0 for x in
                         (target.execute('select v from kv where k=?',(name,)).fetchone()
                          for name in ('epoch:*','epoch:'+str(a))))
            if epochs==epoch and (v[0] if v else 0)==revision:
                target.execute('insert or replace into rollup values(?,?,?,?,?)',(*key,tag,body))
    except sqlite3.OperationalError as exc:
        # Cache publication is optional during writer contention.
        if 'locked' not in str(exc) and 'busy' not in str(exc):
            raise
        st.skipped=getattr(st,'skipped',0)+1


def decode_block(blob):
    try:
        decoder=zlib.decompressobj()
        raw=decoder.decompress(blob,1048576)
        if not decoder.eof or decoder.unused_data:
            return
        pair,monthly=json.loads(raw)
        for part in pair:
            if len(part['hours'])!=24 or len(part['heat'])!=7:
                return
            if sum(part['hours'])!=sum(map(sum,part['daily'].values())):
                return
        return pair,monthly
    except (zlib.error,ValueError,TypeError,KeyError):
        return


def partitioned(st,a,c,cat,name,begin,end,skip,rev,empty,compute,merge):
    db=st.db
    # Fewer than 128 rows can never produce a persistent block. Probe the
    # clustered key, then skip block lookups and an extra merge for tiny chats.
    first = db.execute('''select id, exists(select 1 from msg where a=? and c=? limit 1 offset 127)
                          from msg where a=? and c=? order by id limit 1''', (a,c,a,c)).fetchone()
    if not first or not first[1]:
        return compute(db,a,c,cat,name,begin,end,' and +t>=? and +t<? order by id',skip)
    result=[empty(),empty()]
    monthly={}
    epoch=st.parts_key[2]
    tag=json.dumps([FORMAT,BLOCK,zone_key(),cat,sorted(skip),st.partial_end]+([begin] if cat=="channel" else []))
    cursor=0
    while cursor<=MAX_ID:
        row = first if not cursor else db.execute(
            'select id from msg where a=? and c=? and id>=? order by id limit 1', (a,c,cursor)).fetchone()
        if not row:
            break
        part=row[0]//BLOCK
        cursor=(part+1)*BLOCK
        key=(a,c,part)
        saved=db.execute('select body from rollup where a=? and c=? and part=? and tag=?',(*key,tag)).fetchone()
        piece=decode_block(saved[0]) if saved else None
        if not piece:
            piece=compute(db,a,c,cat,'',begin,end,
                          ' and +t>=? and +t<? and id>=? and id<? order by id',skip,(cursor-BLOCK,cursor))
            st.rebuilt=getattr(st,'rebuilt',0)+1
            n=sum(r['n'] for r in piece[0][0]['rows'])
            if n>=128:
                body=zlib.compress(json.dumps(piece,separators=(',',':')).encode(),1)
                if len(body)<=min(65536,n*8):
                    persist_block(st,key,tag,body,rev,epoch)
        else:
            st.hits=getattr(st,'hits',0)+1
        pair,months=piece
        for month,(inc,out) in months.items():
            dest=monthly.setdefault(month,[0,0])
            dest[0]+=inc
            dest[1]+=out
        for dest,b in zip(result,pair):
            if b['rows']:
                merge(dest,b)
    for dest in result:
        rows=dest['rows']
        if rows:
            dest['rows']=[dict(c=c,name=name,cat=cat,first=min(x['first'] for x in rows),
                last=max(x['last'] for x in rows),d=len(dest['daily']),
                **{k:sum(x[k] for x in rows) for k in ('s','i','n','m')})]
    return result,monthly
