from social import *

WEIGHTS=[20,20,15,15,10,10,10]


def model_settings(v):
    weights=v.get('weights',WEIGHTS)
    if not isinstance(weights,list) or len(weights)!=7 or any(type(w)!=int or not 0<=w<=100 for w in weights) or not sum(weights):
        raise ValueError('weights')
    return dict(enabled=v.get('enabled') is True,weights=weights)


def symmetric(pair):
    return 2*min(pair)/sum(pair) if sum(pair) else None


def silence_test(days,end,horizon):
    # At origin t, only gaps ending on or before t can influence the forecast.
    # Compare against persistence of inactivity over the previous equal window.
    index=hits=base=trials=0
    history=Counter()
    for origin in range(days[0]+90,end+1,horizon):
        while index+1<len(days) and days[index+1]<=origin:
            history[days[index+1]-days[index]]+=1
            index+=1
        if index<5 or origin+horizon>end:
            continue
        age=origin-days[index]
        tail=sum(n for gap,n in history.items() if gap>age)
        if tail<5:
            continue
        prediction=sum(n for gap,n in history.items() if gap>age+horizon)*2>tail
        actual=index+1==len(days) or days[index+1]>origin+horizon
        hits+=prediction==actual
        base+=(age>=horizon)==actual
        trials+=1
    age=end-days[-1]
    matches=[b-a for a,b in zip(days,days[1:]) if b-a>age]
    estimate=None
    if len(matches)>=10 and trials>=10 and hits>base:
        estimate=sum(g>age+horizon for g in matches)*2>len(matches)
    return dict(horizon=horizon,trials=trials,hits=hits,baseline=base,estimate=estimate,matches=len(matches))


def relationship(data,info,weights,forecast=True):
    end=min(date.today(),date.fromisoformat(data['hi'])).toordinal()
    days=sorted(date.fromisoformat(d).toordinal() for d in data['daily'] if date.fromisoformat(d).toordinal()<=end)
    if len(days)<6 or days[-1]-days[0]<60:
        return None
    gaps=[b-a for a,b in zip(days,days[1:])]
    typical=distribution(Counter(gaps))['median']
    age=end-days[-1]
    regularity=sum(min(x,typical)/max(x,typical) for x in gaps)/len(gaps)
    span=max(30,typical*2)
    periods={(end-d)//span for d in days}
    stability=len(periods)/(1+(end-days[0])//span)
    threshold=max(30,typical*3)
    returns=sum(g>=threshold for g in gaps)
    recent=sum(d>end-span for d in days)
    prior=sum(end-2*span<d<=end-span for d in days)
    trend=min(1,recent/prior) if prior and end-days[0]>=2*span-1 else None
    consistency=[(v['median']+1)/(v['p90']+1) for v in info['responses'] if v and v['n']>=10]
    values=[regularity,stability,symmetric(info['starts']),returns/(returns+int(age>=threshold)) if returns or age>=threshold else None,
            trend,symmetric([data['sent'],data['total']-data['sent']]),sum(consistency)/len(consistency) if consistency else None]
    usable=[(v,w) for v,w in zip(values,weights) if v is not None and w]
    score=round(100*sum(v*w for v,w in usable)/sum(w for v,w in usable)) if usable else None
    return dict(values=values,score=score,age=age,typical=typical,active=len(days),
                forecast=[silence_test(days,end,h) for h in (7,30,90)] if forecast else [])


class ScoreHistory:
    # Accumulate prefix snapshots. The next month's first message must not enter the previous prefix.
    def __init__(self,end,weights):
        self.end=end
        self.weights=weights
        self.days={}
        self.total=self.sent=0
        self.series=[]
        self.boundary=None

    def before(self,day,turns,info):
        if self.boundary is None:
            self.boundary=(day.replace(day=1)+32*DAY).replace(day=1)-DAY
        while self.boundary<day and self.boundary<self.end:
            self.emit(self.boundary,turns,info)
            self.boundary=((self.boundary+DAY)+32*DAY).replace(day=1)-DAY

    def emit(self,end,turns,info):
        if not self.days:
            return
        prefix=dict(daily=self.days,hi=str(end),total=self.total,sent=self.sent)
        stats=dict(starts=info['starts'],responses=[distribution(h) for h in turns.hist])
        result=relationship(prefix,stats,self.weights,forecast=False)
        if result and result['score'] is not None:
            self.series.append(dict(date=str(end),score=result['score'],values=result['values'],days=result['active']))

    def add(self,day,out):
        if day<=self.end:
            self.days[str(day)]=True
            self.total+=1
            self.sent+=out

    def finish(self,turns,info):
        self.before(self.end,turns,info)
        self.emit(self.end,turns,info)
        info['scoreHistory']=self.series



def activity_forecast(data):
    """Rolling-origin baseline and one-step calibration on completed local days."""
    end=date.fromisoformat(data['hi'])
    if end>=date.today():
        end=date.today()-DAY
    start=date.fromisoformat(data['lo'])
    span=max(0,(end-start).days+1)
    counts=[sum(data['daily'].get(str(start+i*DAY),(0,0))) for i in range(span)]
    active=[i for i,x in enumerate(counts) if x]
    gaps=sorted(b-a for a,b in zip(active,active[1:]))
    result=dict(gap=gaps[len(gaps)//2] if gaps else None,
                trend=[sum(counts[-60:-30]),sum(counts[-30:])] if span>=60 else None,windows=[])
    for horizon in (7,30):
        windows=[sum(counts[i:i+horizon]) for i in range(span%horizon,span-horizon+1,horizon)]
        train=[]
        bins=[[0,0.,0] for _ in range(5)]
        hits=base=trials=0.
        for value in windows:
            if len(train)>=10:
                recent=train[-10:]
                estimate=(sum(x>0 for x in recent)+1)/12
                baseline=sum(x>0 for x in train)/len(train)
                actual=int(value>0)
                hits+=(estimate-actual)**2
                base+=(baseline-actual)**2
                trials+=1
                bucket=bins[min(4,int(estimate*5))]
                bucket[0]+=1
                bucket[1]+=estimate
                bucket[2]+=actual
            train.append(value)
        calibrated=bool(trials>=20 and sum(abs(p-y) for _,p,y in bins)/trials<=.10 and hits+.01*trials<base)
        ordered=sorted(train[-10:]) if len(train)>=10 else []
        result['windows'].append(dict(days=horizon,trials=int(trials),brier=round(hits/trials,4) if trials else None,
             baseline=round(base/trials,4) if trials else None,range=[ordered[1],ordered[-2]] if ordered else None,
             probability=(sum(x>0 for x in train[-10:])+1)/12 if calibrated else None))
    return result
