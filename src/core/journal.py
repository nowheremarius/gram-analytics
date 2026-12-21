from core import *
from achievements import achievement_rows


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
            period, direction, state=(q.get('period','custom'),q.get('direction','reach'),q.get('state','active'))
            if period not in ('day','week','month','custom') or direction not in ('reach','limit') or state not in ('active','paused','finished'):
                raise ValueError('goal')
            item.update(metric=q['metric'],target=int(q['target']),period=period,direction=direction,state=state)
            old=st.get(key,[])
            old=next((g for g in old if g['uid']==uid),{})
            if state=='finished':
                item['finished']=old.get('finished',str(date.today()))
            if state=='paused':
                item['paused']=old.get('paused',str(date.today()))

        items.append(item)
    with st.db:
        st.put(key,sorted(items,key=lambda x:x['start'],reverse=True))


def journal(st,a,data,page,goal_days=None):
    out={}
    if page=='Calendar':
        out['notes']=st.get('notes:'+str(a),[])
    if page=='Goals':
        goals=st.get('goals:'+str(a),[])
        if goals:
            cfg=st.filters(a)
            today=date.today()
            covered=st.get('complete:'+str(a),0) if not st.get('incomplete:'+str(a)) and not cfg['days'] else 0
            asof=datetime.fromtimestamp(covered).date() if covered else date.min
            first=st.db.execute('select min(t) from msg where a=?',(a,)).fetchone()[0]
            earliest=datetime.fromtimestamp(first).date() if first else date.max
            start=min(date.fromisoformat(g['start']) for g in goals)
            if goal_days is not None:
                values={date.fromisoformat(k):v for k,v in goal_days.items()}
            else:
                query=achievement_rows(st,a,cfg,stamp(start))
                values={}
                for _,_,t,o,_,_,_ in query:
                    key=datetime.fromtimestamp(t).date()
                    current=values.setdefault(key,[0,0])
                    current[0]+=1
                    current[1]+=o
            for g in goals:
                start,end=map(date.fromisoformat,(g['start'],g['end']))
                freeze=g.get('paused') or g.get('finished')
                now=min(today,date.fromisoformat(freeze)) if freeze else today
                period=g.get('period','custom')
                direction=g.get('direction','limit' if g['metric']=='limit' else 'reach')
                def count(lo,hi):
                    vals=(v for d,v in values.items() if lo<=d<=hi)
                    return sum((v[1] if g['metric']=='sent' else 1 if g['metric']=='days' else v[0]) for v in vals)
                periods=[]
                cursor=start
                while cursor<=min(end,max(start,now)):
                    last=(cursor if period=='day' else cursor+DAY*(6-cursor.weekday()) if period=='week'
                          else next_month(cursor)-DAY if period=='month' else end)
                    last=min(last,end)
                    periods.append((cursor,last))
                    cursor=last+DAY
                def row(lo,hi):
                    value=count(lo,min(hi,now))
                    if direction=='limit':
                        result='exceeded' if value>g['target'] else 'active' if hi>=today else 'success' if hi<asof and lo>=earliest and (not freeze or hi<now) else 'unknown'
                    else:
                        result='success' if value>=g['target'] else 'not-met' if hi<asof and lo>=earliest and hi<now else 'active' if hi>=today else 'unknown'
                    return dict(lo=str(lo),hi=str(hi),value=value,result=result)
                history=[row(lo,hi) for lo,hi in periods[-13:]]
                g.update(history=history[:-1],direction=direction,period=period,**history[-1])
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
