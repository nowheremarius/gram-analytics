"""Profile local SQLite calls/row stepping separately from Python and the JSON handoff."""
from pathlib import Path
import json,os,sys,time,statistics,sqlite3
def main():
    from analysis_ext import Store,ViewCache,view_snapshot,event
    # Wrap the builtin sqlite API, including iterator stepping: time includes wrappers.
    class Cursor:
        def __init__(self,base,p):self.base=base;self.p=p
        def __iter__(self):return self
        def __next__(self):return self.p.timed(next,self.base)
        def fetchone(self):return self.p.timed(self.base.fetchone)
        def fetchall(self):return self.p.timed(self.base.fetchall)
        def __getattr__(self,k):return getattr(self.base,k)
    class Probe:
        def __init__(self,db):self.db=db;self.sql=0;self.calls=0
        def timed(self,fn,*args):
            t=time.perf_counter_ns()
            try:return fn(*args)
            finally:self.sql+=time.perf_counter_ns()-t
        def execute(self,*args):
            self.calls+=1
            return Cursor(self.timed(self.db.execute,*args),self)
        def __getattr__(self,k):return getattr(self.db,k)
    s=Store(':memory:'); now=int(time.time())
    s.add([event(7,'u'+str(10+i%25),'person','Fixture '+str(i%25),i+1,now-(35*i),i%2,'text','synthetic') for i in range(10000)])
    s.reader=True;p=Probe(s.db);s.db=p
    samples={}
    for mode in ('menu','annual','period','friend','pass'):
        row=[]
        q=dict(a=7,active=7,page='Reports',lo='2026-01-01',hi='2026-12-31',reportPeer='u10',scope='',reportMode=mode)
        for i in range(5):
            p.calls=p.sql=0;t=time.perf_counter_ns();r=view_snapshot(s,q,ViewCache());v=time.perf_counter_ns()
            wire=json.dumps(r,separators=(',',':')).encode();f=time.perf_counter_ns()
            row.append([p.calls,p.sql/1e6,(v-t-p.sql)/1e6,(f-v)/1e6,len(wire)])
        samples[mode]=[round(statistics.median(x),2) for x in zip(*row)]
    print(json.dumps(samples))
if __name__=='__main__':main()
