from core import *


def rules(value):
    out={}
    for k,default,lo,hi in [('gap',30,1,180),('breakHours',8,1,168),('nightStart',0,0,23),('nightEnd',6,0,23)]:
        n=value.get(k,default)
        if type(n)!=int or not lo<=n<=hi:
            raise ValueError('interval')
        out[k]=n
    if out['nightStart']==out['nightEnd'] or out['breakHours']*60<=out['gap']:
        raise ValueError('interval')
    return out


def distribution(hist):
    n=sum(hist.values())
    if not n:
        return None
    values=sorted(hist)
    def quantile(p):
        seen=0
        for x in values:
            seen+=hist[x]
            if seen*100>=p*n:
                return x
    bins=[0]*5
    for v,count in hist.items():
        bins[sum(v>b for b in (10,60,300,900))]+=count
    return dict(n=n,mean=round(sum(x*y for x,y in hist.items())/n,1),
                median=quantile(50),p90=quantile(90),fast=values[0],bins=bins)


class TurnStats:
    # Bounded by session gap in seconds. A burst ends at the last same-author message.
    def __init__(self,detail):
        self.hist=[Counter(),Counter()]
        self.previous=None
        self.detail=detail
        self.hours={}
        self.months={}
        self.lengths=Counter()
        self.days=[0]*7
        self.size=0

    def add(self,local,out,gap,new,size,start,t):
        if new and self.detail and self.size>=2:
            self.lengths[self.duration]+=1
        self.size=size
        self.duration=t-start
        if not new and size==2:
            self.days[datetime.fromtimestamp(start).weekday()]+=1
        if not new and self.previous!=out:
            self.hist[out][gap]+=1
            if self.detail:
                for table,key in ((self.hours,local.hour),(self.months,str(local.date())[:7])):
                    pair=table.setdefault(key,[[0,0],[0,0]])[out]
                    pair[0]+=gap
                    pair[1]+=1
        self.previous=out

    def finish(self,info):
        info['responses']=[distribution(h) for h in self.hist]
        if self.detail:
            if self.size>=2:
                self.lengths[self.duration]+=1
            info.update(responseMonths=self.months,responseHours=self.hours,
                        sessionSpan=distribution(self.lengths),sessionDays=self.days)


def attention(rows):
    counts=sorted((r['s'] for r in rows if r['cat']=='person' and r['s']),reverse=True)
    total=sum(counts)
    n=len(counts)
    if not n:
        return dict(total=0,hhi=None,shares=[])
    hhi=(n*sum(x*x for x in counts)-total*total)/((n-1)*total*total) if n>1 else 1
    return dict(total=total,hhi=hhi,shares=[sum(counts[:k])/total for k in (3,5,10)])
