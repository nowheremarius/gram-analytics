"""A/B fresh-process overview full rebuild (wall and CPU). Use two explicit source roots."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
if __name__=='__main__':
    old,new,count=sys.argv[1:4]
    bench=str(Path(__file__).resolve().parent)
    code="""from benchmark_beta4 import populate
from analysis_ext import Store,ViewCache,view_snapshot
import time,sys,json
s=Store(':memory:');populate(s,int(sys.argv[1]));s.reader=True
q=dict(a=1,active=1,page='Overview',hi='2026-12-18')
w=time.perf_counter();c=time.process_time()
r=view_snapshot(s,q,ViewCache())
assert r['data']['total']==int(sys.argv[1]),r['data']['total']
print(json.dumps([round(time.perf_counter()-w,3),round(time.process_time()-c,3)]))"""
    for path in (old,new,new,old):
        v=subprocess.check_output([sys.executable,'-B','-c',code,count],env=dict(os.environ,PYTHONPATH=str(Path(path).resolve()/'src/core')+os.pathsep+bench))
        print(path,count,v.decode().strip(),flush=True)
