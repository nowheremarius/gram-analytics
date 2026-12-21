"""Upgrade acceptance: argv[1] = previous source directory; never opens a real account database."""
from pathlib import Path
import json,sqlite3,subprocess,sys,tempfile
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    original=Path(sys.argv[1]).resolve()
    data={'filters:7':dict(exclude=['u13']),'legacy-opaque:7':{'v':1},'layout:7':dict(hidden=[2,13],order=[2,1,3]),'pins:7':['u12'],'full:7:u12':[5,0,5],'templates:7':[dict(title='Fixture')],'navigation:7':dict(order=list(range(22)),pinned=[2],hidden=[],folded=[]),'goals:8':[dict(uid='8',start='2024-01-01',end='2024-01-31',metric='sent',target=10)],'appearance:7':dict(motion='off',density='dense')}
    with tempfile.TemporaryDirectory() as td:
        db=str(Path(td)/'old.sqlite')
        create="""from core import *;import json,sys
st=Store(sys.argv[1]);st.add([event(a,'u12','person','Test',1,1704067200,1,'text','fixture') for a in (7,8)])
with st.db:
 for k,v in json.loads(sys.argv[2]).items():st.put(k,v)
st.db.close()"""
        import os
        def run(base,code):
            env=dict(os.environ,PYTHONPATH=str(base/'src/core'))
            subprocess.run([sys.executable,'-B','-c',code,db,json.dumps(data)],env=env,check=True)
        run(original,create)
        check="""from analysis_ext import *;import json,sys
st=Store(sys.argv[1])
assert st.db.execute('pragma integrity_check').fetchone()==('ok',)
for k,v in json.loads(sys.argv[2]).items():assert st.get(k)==v,k
for a in (7,8):
 q=dict(page='Overview',a=a,active=a,hi='2024-02-01',scope='')
 result=view_snapshot(st,q,ViewCache()); assert result['data']['total']==1 and result['a']==a
assert len(list(st.db.execute('select * from msg')))==2
st.db.close()"""
        for _ in range(2):run(root,check)
        print('PASS: previous Store → 2.0.0 → 2.0.0; two accounts; exclusions, layout, cursor, templates, pins, custom goals and opaque preferences unchanged.')
