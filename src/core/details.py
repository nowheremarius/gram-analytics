from core import *


def field(value,key,default=None):
    return value.get(key,default) if isinstance(value,dict) else getattr(value,key,default)


def positive(value):
    return value if type(value)==int and 0<value<2**63 else None


def enrich(row,msg):
    # Sparse metadata only. Never copy text, access hashes, recent reactors or names.
    if not row:
        return row
    author=sticker=pack=reactions=None
    if row[13]=='group':
        peer=field(msg,'from_id')
        author=positive(field(peer,'user_id',peer))
    if row[5]=='sticker':
        doc=field(field(msg,'media'),'document')
        sticker=positive(field(doc,'id'))
        for attr in field(doc,'attributes',[]) or []:
            if type(attr).__name__=='TL_documentAttributeSticker':
                pack=positive(field(field(attr,'stickerset'),'id'))
    obj=field(msg,'reactions')
    results=field(obj,'results')
    if isinstance(results,(list,tuple)) and not field(obj,'reactions_as_tags') and len(results)<=128:
        reactions=[]
        for item in results:
            r=field(item,'reaction')
            count=positive(field(item,'count'))
            emoji=field(r,'emoticon')
            custom=positive(field(r,'document_id'))
            if not count or count>2**31:
                reactions=None
                break
            if custom:
                key='custom:'+str(custom)
            elif isinstance(emoji,str) and re.fullmatch(r'[\U0001F000-\U0001FAFF\u200d\u2600-\u27bf\ufe0f]{1,24}',emoji):
                key=emoji
            else:
                key='other'
            chosen=field(item,'chosen_order')
            mine=None if field(obj,'min') or type(r).__name__=='TL_reactionPaid' else int(type(chosen)==int and chosen>=0)
            reactions.append([key,count,mine])
    if author or sticker or reactions is not None:
        if not isinstance(row,EditedEvent):
            row=EditedEvent(row)
        row.details=(author,sticker,pack,None if reactions is None else json.dumps(reactions,separators=(',',':')))
    return row


def message_details(db,a,data,authors_only=False):
    participants,stickers,packs,counts=Counter(),Counter(),Counter(),Counter()
    known=sent=received=chosen_samples=authors=identified=0
    # Batch bounded lists to stay below the legacy SQLite parameter limit.
    peers = [row['c'] for row in data['rows']]
    cols = 'd.author, null, null, null, 0' if authors_only else 'd.author,d.sticker,d.pack,d.reactions,m.o'
    for pos in range(0, len(peers), 500):
        batch = peers[pos:pos+500]
        marks = ','.join('?'*len(batch))
        query = f'''select {cols}
          from msg_extra d cross join msg m on m.a=d.a and m.c=d.c and m.id=d.id
          where d.a=? and d.c in ({marks}) and m.t>=? and m.t<?''' + data['where'] + (' and d.author is not null' if authors_only else '')
        args = (a, *batch, data['start'], data['end'], *data['excluded'])
        for author,sticker,pack,raw,out in db.execute(query, args):
            if author:
                authors+=1
                participants[author]+=1
            if sticker:
                identified+=1
                stickers[sticker]+=1
            if pack:
                packs[pack]+=1
            if raw is not None:
                known+=1
                items=json.loads(raw)
                if all(mine is not None for _,_,mine in items):
                    chosen_samples+=1
                for name,n,mine in items:
                    counts[name]+=n
                    if mine is not None:
                        sent+=mine
                        if out:
                            received+=n-mine
    def top(counter):
        return [(str(k),v) for k,v in counter.most_common(10)]
    return dict(authors=authors,participants=top(participants),members=len(participants),
                stickers=top(stickers),packs=top(packs),identified=identified,
                samples=known,chosenSamples=chosen_samples,sent=sent,received=received,
                reactions=top(counts),total=sum(counts.values()))


def metadata_key(a,c,lo,hi):
    return f'meta:{a}:{c}:{lo}:{hi}'


def metadata_page(st,a,c,lo,hi,limit):
    cfg=st.filters(a)
    chat=st.db.execute('select cat,name from chat where a=? and c=?',(a,c)).fetchone()
    if not chat or c in cfg['exclude'] or chat[0] in cfg['hide'] or chat[0]=='saved':
        raise ValueError('scope')
    key=metadata_key(a,c,lo,hi)
    upper=st.get(key,MAX_ID+1)
    if type(upper)!=int or not 1<=upper<=MAX_ID+1:
        raise ValueError('cursor')
    skip=cfg['skip']
    where=' and m.k not in ('+','.join('?'*len(skip))+')' if skip else ''
    query='''select m.id,m.t,m.k,m.o from msg m left join msg_extra x using(a,c,id)
       where m.a=? and m.c=? and m.id<? and m.t>=? and m.t<?
       and (x.reactions is null or (?='group' and x.author is null)
           or (m.k='sticker' and (x.sticker is null or x.pack is null)))'''+where+' order by m.id desc limit ?'
    rows=list(st.db.execute(query,(a,c,upper,stamp(lo),stamp(hi+DAY),chat[0],*skip,limit)))
    return key,(c,*chat),rows


