"""Separate interpreter per version. Measure Store.add and score finalization."""
import sys,tempfile,statistics,json,time
from pathlib import Path
src,n,log=sys.argv[1:]
sys.path.insert(0,str(Path(src)/'src/core'))
from achievements import *
n=int(n)
with tempfile.TemporaryDirectory() as d:
    st=Store(str(Path(d)/'fixture.db'))
    ts=stamp(date(2024,1,1))
    elapsed=[]
    for start in range(0,n,4000):
        batch=[event(7,'u'+str(10+i%113),'person','Contact',i+1,ts+10*i,i%2,'text','fixture') for i in range(start,min(n,start+4000))]
        t=time.perf_counter()
        assert st.add(batch)==len(batch)
        elapsed.append(time.perf_counter()-t)
    t=time.perf_counter()
    for i in range(0,len(batch),500):assert st.add(batch[i:i+500])==0
    dup=time.perf_counter()-t
    assert st.db.execute('pragma quick_check').fetchone()==('ok',)
    st.db.close()
# Time only the threshold projection for each achievement. Shared scan is timed separately.
costs=[]
for spec in ACHIEVEMENTS:
    def finalize():
        return dict(spec,value=round(0,3),earned=False,
            remaining=round(achievement_progress(0,spec['target'])[1],3),
            crossed=None,peer=None,source='local',insufficient=spec['metric']=='silence')
    trials=[]
    for i in range(5):
        t=time.perf_counter_ns()
        for j in range(2000):finalize()
        trials.append((time.perf_counter_ns()-t)/2000000)
    costs.append([spec['ru'],spec['metric'],statistics.median(trials)])
Path(log).write_text(json.dumps(dict(n=n,add=sum(elapsed),dup=dup,costs=costs)),encoding='utf8')
print(n,sum(elapsed),dup)
