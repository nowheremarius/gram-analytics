from core import *


def save_entry(st,a,q):
    kind=q['kind']
    if not a or kind not in ('notes','goals'):
        raise ValueError('kind')
    key=kind+':'+str(a)
    items=st.get(key,[])
    uid=q.get('uid')
    if uid and not any(x['uid']==uid for x in items):
        raise ValueError('entry')
    items=[x for x in items if x['uid']!=uid]
    if not (uid and q.get('remove') is True):
        start,end=date.fromisoformat(q['start']),date.fromisoformat(q['end'])
        title=str(q['title']).strip()[:80]
        if start.year<2013 or end<start or end.year>2100 or not title or len(items)>=500:
            raise ValueError('entry')
        item=dict(start=str(start),end=str(end),title=title,uid=uid or next_uid(items))
        if kind=='notes':
            code=q.get('code','')
            if code and not st.db.execute('select 1 from chat where a=? and c=?',(a,code)).fetchone():
                raise ValueError('chat')
            color=q.get('color','')
            if not re.fullmatch('#[0-9a-fA-F]{6}',color):
                raise ValueError('color')
            item.update(code=code,color=color,icon=str(q.get('icon',''))[:4],body=str(q.get('body',''))[:500],
                        category=str(q.get('category',''))[:40])
        else:
            if q['metric'] not in ('total','sent','days','limit') or not 1<=int(q['target'])<=10**9:
                raise ValueError('goal')
            item.update(metric=q['metric'],target=int(q['target']))
        items.append(item)
    with st.db:
        st.put(key,sorted(items,key=lambda x:x['start'],reverse=True))


def journal(st,a,data,page):
    out={}
    if page=='Calendar':
        out['notes']=st.get('notes:'+str(a),[])
    if page=='Goals':
        goals=st.get('goals:'+str(a),[])
        for g in goals:
            start,end=g['start'],min(g['end'],str(date.today()))
            values=[v for d,v in data['daily'].items() if start<=d<=end]
            g['value']=len(values) if g['metric']=='days' else sum(v[0] if g['metric']=='sent' else sum(v) for v in values)
        out['goals']=goals
    return out


def anomalies(data):
    # Compare against preceding four weeks including inactive days.
    start=date.fromisoformat(data['lo'])
    end=min(date.today(),date.fromisoformat(data['hi']))
    window=[]
    hits=[]
    for i in range((end-start).days+1):
        day=start+DAY*i
        n=sum(data['daily'].get(str(day),()))
        if len(window)==28:
            mean=sum(window)/28
            sd=(sum((x-mean)**2 for x in window)/28)**.5
            if abs(n-mean)>=max(5,2.5*sd,mean*.6) and (n>mean or day<date.today()):
                hits.append([str(day),n,round(mean,1)])
            window.pop(0)
        window.append(n)
    return sorted(hits,key=lambda v:-abs(v[1]-v[2]))[:15]


def next_month(d):
    return (d.replace(day=28)+DAY*4).replace(day=1)


def eras(data,ranks,manual):
    # Consecutive calendar months. An empty month represents a coverage gap,
    # never evidence of a change in a person's attitude.
    lo=date.fromisoformat(data['lo'])
    hi=date.fromisoformat(data['hi'])
    months=[]
    d=lo.replace(day=1)
    while d<=hi:
        m=str(d)[:7]
        months.append((m,data['months'].get(m,0),{c:n for c,n,_ in ranks.get(m,[])}))
        d=next_month(d)
    if not months:
        return []
    starts={months[0][0]:''}
    if manual:
        for mark in manual:
            if mark['month']<=months[0][0]:
                starts[months[0][0]]=mark['title']
            elif mark['month']<=months[-1][0]:
                starts[mark['month']]=mark['title']
    else:
        for i in range(2,len(months)-1):
            if months[i-1][0] in starts:
                continue
            before,after=months[i-2:i],months[i:i+2]
            left,right=[sum(x[1] for x in part) for part in (before,after)]
            old,new=[set().union(*(set(x[2]) for x in part)) for part in (before,after)]
            volume=max(left,right)>=max(40,2*min(left,right))
            shift=min(len(old),len(new))>=3 and len(old&new)*3<len(old|new)
            if volume or shift:
                starts[months[i][0]]=''
    result=[]
    for m,n,peers in months:
        if m in starts:
            result.append(dict(month=m,title=starts[m],total=0,contacts=Counter(),peak=0,best=m))
        current=result[-1]
        current['contacts'].update(peers)
        current['total']+=n
        current['end']=m
        if n>current['peak']:
            current.update(peak=n,best=m)
    for item in result:
        first=max(lo,date.fromisoformat(item['month']+'-01'))
        last=min(hi,next_month(date.fromisoformat(item['end']+'-01'))-DAY)
        item.update(days=(last-first).days+1,start=str(first),until=str(last),
                    leaders=item.pop('contacts').most_common(3))
    return result


def save_eras(st,a,items):
    if not a or not isinstance(items,list) or len(items)>180:
        raise ValueError('eras')
    clean=[]
    for item in items:
        d=date.fromisoformat(item['month']+'-01')
        if not 2013<=d.year<=date.today().year+1 or clean and clean[-1]['month']>=item['month']:
            raise ValueError('month')
        clean.append(dict(month=str(d)[:7],title=str(item['title'])[:64].strip()))
    with st.db:
        st.put('eras:'+str(a),clean)
