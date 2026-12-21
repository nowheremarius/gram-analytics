"""Compare page output with an earlier source tree in separate interpreters."""
import sys,json,time,sqlite3,hashlib
from pathlib import Path
src,dbfile,log=sys.argv[1:]
sys.path.insert(0,str(Path(src)/'src/core'))
from analysis_ext import *
st=Store.__new__(Store)
st.reader=True
st.db=sqlite3.connect(Path(dbfile).resolve().as_uri()+'?mode=ro',uri=True)
st.db.execute('pragma query_only=ON')
cache=ViewCache()
with open(log,'w') as f:
    for page in 'Overview Goals Diagnostics Reports Settings Messages Chats Activity Media Insights Relationships Timeline Race Galaxy Records Rewind Calendar DNA Compare Pulse Museum'.split():
        q=dict(page=page,a=7,active=7,authorsOnly=True,scope='person' if page in ('Relationships','Race','Galaxy') else '')
        t=time.perf_counter()
        v=view_snapshot(st,q,cache)
        v.pop('stamp',None)
        if v['health']:
            for key in ('ms','build','bytes','hits','previous','fragments','cache','rebuilt'):
                v['health'].pop(key,None)
        hashes={k:hashlib.sha256(json.dumps(val,sort_keys=True,ensure_ascii=False).encode()).hexdigest() for k,val in v.items()}
        print(json.dumps([page,hashes]),file=f,flush=True)
        print(page,round(time.perf_counter()-t,2),flush=True)
st.db.close()
