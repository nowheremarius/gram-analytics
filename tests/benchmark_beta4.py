"""API-only benchmark. Run each revision in its own process, e.g.
PYTHONPATH=<revision>/src/core python -B tests/benchmark_beta4.py /tmp/gram-bench.json
"""
from pathlib import Path
import json, math, platform, sqlite3, statistics, sys, time
from datetime import date, datetime
from analysis_ext import view_snapshot, ViewCache
from core import Store, event, stamp, DAY


def runs(n, op):
    samples=[]
    for i in range(n):
        start=time.perf_counter_ns()
        op()
        samples.append(round((time.perf_counter_ns()-start)/1e6,4))
    sorted_=sorted(samples)
    return dict(samples=samples,median=round(statistics.median(samples),4),
                p95=sorted_[math.ceil(n*.95)-1])


def populate(st,count):
    lo=stamp(date(2025,1,1))
    for start in range(0,count,10000):
        batch=[]
        for i in range(start,min(count,start+10000)):
            k=i%50
            kind=['text','text','voice','photo','video'][i%5]
            t=lo+(i*(364*86400)//max(1,count))
            batch.append(event(1,f'u{k+2}','person',f'Synthetic {k+2}',i+1,t,i%3!=0,kind))
        st.add(batch)

def run(count):
    st=Store(':memory:')
    populate(st,count)
    cache=ViewCache()
    q=dict(a=1,active=1,lo='2025-01-01',hi='2025-12-31',page='Overview')
    def view(page, cache_=cache, **opts):
        return view_snapshot(st,dict(q,page=page,**opts),cache_)
    def clear():
        with st.db:
            for table in ('rollup','summary','block_cache'):
                if st.db.execute('select 1 from sqlite_master where name=?',(table,)).fetchone():
                    st.db.execute('delete from '+table)
    def recalc():
        clear()
        assert view('Overview',ViewCache())['data']['total']==count
    result={
        'sql':runs(21,lambda:st.db.execute('select count(*),sum(o) from msg where a=1').fetchone()),
        'initial':runs(3,recalc),
        'fresh':runs(5,lambda:view('Overview',ViewCache())),
    }
    view('Overview')
    result['warm']=runs(21,lambda:view('Overview'))
    result['menu']=runs(5,lambda:view('Reports',ViewCache(),reportMode='menu'))
    result['annual']=runs(3,lambda:view('Reports',ViewCache(),reportMode='annual'))
    result['friend']=runs(3,lambda:view('Reports',ViewCache(),reportMode='friend',reportPeer='u2'))
    pages=('Overview','Chats','Calendar','Media','Overview')
    for page in pages:
        view(page)
    i=iter(pages*5)
    result['transitions']=runs(25,lambda:view(next(i)))
    st.db.close()
    return result


def stress(count):
    import gc,tracemalloc
    st=Store(':memory:')
    populate(st,count)
    cache=ViewCache()
    q=dict(a=1,active=1,lo='2025-01-01',hi='2025-12-31')
    pages=('Overview','Chats','Calendar','Media','Overview')
    for p in pages:
        view_snapshot(st,dict(q,page=p),cache)
    loop=iter(pages*200)
    gc.collect()
    tracemalloc.start()
    times=runs(1000,lambda:view_snapshot(st,dict(q,page=next(loop)),cache))
    gc.collect()
    live,peak=tracemalloc.get_traced_memory()
    entries=len(cache)
    cache.clear()
    st.db.close()
    gc.collect()
    freed=tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return dict(times=times,python_live_mib=round(live/1048576,3),python_peak_mib=round(peak/1048576,3),
                python_after_clear_mib=round(freed/1048576,3),cache_entries=entries)


def saved_summary(directory,count):
    import tempfile
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        path=str(Path(tmp)/'analytics.db')
        loader=Store(path)
        populate(loader,count)
        loader.publisher=sqlite3.connect(path)
        q=dict(a=1,active=1,page='Overview')
        start=time.perf_counter_ns()
        assert view_snapshot(loader,q,ViewCache())['data']['total']==count
        cold=(time.perf_counter_ns()-start)/1e6
        loader.publisher.close()
        loader.db.close()
        st=Store(path)
        def read():
            st.from_disk=False
            view_snapshot(st,q,ViewCache())
            assert bool(st.from_disk)==bool(count),'persistent summary was not used'
        try:
            result=runs(21,read) if count else None
        except AssertionError:
            result=None
        st.db.close()
        return dict(first_pass_ms=round(cold,4),saved=result)


if __name__=='__main__':
    path=Path(sys.argv[1])
    state=dict(platform=platform.platform(),python=platform.python_version(),sqlite=sqlite3.sqlite_version,fixtures={})
    for size in map(int,sys.argv[2:] or ['0','100','10000','100000','500000','1000000']):
        state['fixtures'][str(size)]=saved_summary(str(path.parent),size) if path.stem.endswith('-disk') else stress(size) if path.stem.endswith('-stress') else run(size)
        path.write_text(json.dumps(state,indent=2))
        print('complete',size,flush=True)
