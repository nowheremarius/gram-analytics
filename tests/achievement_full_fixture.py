"""Opt-in high-volume acceptance: earn all 53 non-secret achievements in a chronological stream; no stored Telegram data."""
from datetime import date
import time
from achievements import achievement_score
from core import stamp,DAY
def messages():
    # Ten calendar years and a multi-year return before the uninterrupted activity series.
    yield 'u1','person',stamp(date(2013,1,1)),0,'text',5,None
    yield 'u1','person',stamp(date(2017,1,1)),0,'text',5,None
    start=date(2020,1,1); emitted=0
    for day in range(2001):
        d=stamp(start+day*DAY)
        for j in range(2500 if day<2000 else 1):
            i=emitted;emitted+=1
            peer,cat=('g'+str(i+1),'group') if i<50 else (('u'+str(i-49),'person') if i<550 else ('u1','person'))
            kind='voice' if i<101 else 'photo' if i<1102 else 'video' if i<2103 else 'text'
            # Precisely sortable local times: many night messages, and early morning activity too.
            ts=d+(2 if j<1400 else 6)*3600+j%1400
            yield peer,cat,ts,1,kind,(3001 if i==1500 else 8),3600000 if kind=='voice' else None
if __name__=='__main__':
    begin=time.perf_counter()
    got=achievement_score(messages(),complete=stamp(date(2026,12,1)),now=date(2026,12,1))
    missed=[r['key'] for r in got if not r['earned'] or not r['crossed'] or r['remaining']]
    assert len(got)==53 and not missed,missed
    assert got[11]['value']==5000001 and got[11]['target']==5000000
    print('PASS 53/53 on 5,000,001 outgoing + two incoming events. Secret is outside the catalogue. Seconds:',round(time.perf_counter()-begin,2))
