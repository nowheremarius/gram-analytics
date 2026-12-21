"""Manual deep verification on a synthetic fixture only."""
import sys,time,json,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/core'))
from analysis_ext import *
folder=Path(sys.argv[1])
if not (folder/'fixture.ok').exists():raise ValueError('Synthetic database required')
st=Store.__new__(Store)
st.reader=True
st.db=sqlite3.connect((folder/'analytics.db').resolve().as_uri()+'?mode=ro',uri=True)
st.db.execute('pragma query_only=ON')
cache=ViewCache()
q=dict(a=7,active=7,page='Diagnostics',verify=True)
t=time.perf_counter()
st.stage=lambda i:print('stage',i,round(time.perf_counter()-t,3),flush=True)
info=view_snapshot(st,q,cache)['health']
print({k:info[k] for k in ('checked','consistent','messages','orphans','excluded')},round(time.perf_counter()-t,3),flush=True)
assert info['checked'] and info['consistent'] and not info['orphans']
st.db.close()
