#!/usr/bin/env python3
"""Desktop plugin Python/SQLite + public MawGram SDK's WebApp bridge + headless Chromium."""
import argparse
import hashlib
import json
import os
import queue
import runpy
import sqlite3
import statistics
import sys
import tempfile
import time
import types
from pathlib import Path
from playwright.sync_api import sync_playwright

connect=sqlite3.connect

cli=argparse.ArgumentParser()
cli.add_argument("plugin")
cli.add_argument("output")
cli.add_argument('db')
cli.add_argument('--tag',default='run')
cli.add_argument('--repeat',type=int,default=3)
cli.add_argument('--stress',action='store_true')
cli.add_argument('--interrupt',action='store_true')
args=cli.parse_args()
clock=time.perf_counter
native=types.ModuleType("_extera")
sys.modules["_extera"]=native
events=queue.Queue()
native.self_id=lambda:7
native.peer_info=lambda d:json.dumps(dict(type="user",name="Synthetic "+str(d),bare_id=d,access_hash="1"))
native.run_on_main=lambda f,delay:f()
native.webview_eval=lambda id,s:events.put(s)
native.webview_open=lambda payload:events.put(json.loads(payload))
import _compat,extera_host,exd_webview
_compat.install()
native.webview_close=lambda id:exd_webview.dispatch({"event":"closed","id":id})
plugin_path=Path(args.plugin)
plugin_bytes=plugin_path.read_bytes()
module=runpy.run_path(args.plugin)

def ms(t):
    return round((clock()-t)*1000,2)

def stats(values):
    ordered=sorted(values)
    return dict(n=len(ordered),median=round(statistics.median(ordered),2),
                p95=ordered[min(len(ordered)-1,int(len(ordered)*.95))],max=ordered[-1])

BRIDGE="""
<script>
window.pendingRequests=[];window.perfMarks={long:[], answers:[]};
new PerformanceObserver(entries=>perfMarks.long.push(...entries.getEntries().map(e=>e.duration)))
 .observe({entryTypes:['longtask']});
window.exd={send:x=>pendingRequests.push(x),onMessage:f=>window.handler=f,
 _deliver:x=>{const start=performance.now();window.handler(x);
 if(x.seq)perfMarks.answers.push({seq:x.seq,time:performance.now()-start,unchanged:!!x.unchanged,error:x.error||null});}};
</script>
"""
import psutil,threading,random,shutil
proc=psutil.Process()
dest=Path(args.output)
dest.mkdir(exist_ok=True,parents=True)
base=Path(args.db)
assert (base/'fixture.ok').exists()
dbpath=dest/'analytics.db'
if dbpath.exists() and not (dest/'fixture.ok').exists():
    raise ValueError('Refusing to overwrite an existing non-fixture database')
if not dbpath.exists():
    shutil.copyfile(base/'analytics.db',dbpath)
    (dest/'fixture.ok').touch()
if (dest/(args.tag+'.jsonl')).exists():
    raise ValueError('Pick a new output directory or --tag')
with connect(dbpath) as d:
    d.execute("update kv set v=replace(v,', 0, '||json_extract(v,'$[0]')||']',', 0, 0]') where k like 'full:%'")
d.close()
stats6={}
def add(sql,t):
    v=stats6.setdefault(sql,[0,0]);v[1]+=clock()-t
class Cur(sqlite3.Cursor):
    def __iter__(self):
        while True:
            t=clock();rows=self.fetchmany(128);add(self.sql,t)
            if not rows:return
            yield from rows
class Db(sqlite3.Connection):
    def execute(self,sql,params=()):
        c=self.cursor(Cur);c.sql=sql
        t=clock();c.execute(sql,params);add(sql,t)
        stats6[sql][0]+=1
        if sql not in plans and sql.strip().lower().startswith(('select','with')):
            try:plans[sql]=[i[-1] for i in super().execute('explain query plan '+sql,params)]
            except sqlite3.Error:pass
        return c
plans={}
sqlite3.connect=lambda *a,**kw:connect(*a,**dict(kw,factory=Db))
obs={}
g=module['GramAnalytics'].read_views.__globals__
snap=g['view_snapshot']
def timed(st,q,cache):
    t=clock()
    if 'enqueuedAt' in q and not obs.get('start'):obs['start']=t
    try:return snap(st,q,cache)
    finally:obs['end']=clock()
g['view_snapshot']=timed
with sync_playwright() as pw:
    extera_host.PLUGINS_DIR=str(dest)
    g['get_plugin_dir']=lambda _:str(dest)
    plugin=module["GramAnalytics"]()
    plugin.id="gram_analytics"
    t0=clock()
    plugin.on_plugin_load()
    assert plugin.ready.wait(90)
    print('store',ms(t0),flush=True)

    browser=pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN","/usr/bin/chromium"),args=["--no-sandbox"])
    errors=[]
    def mount():
        page=browser.new_page(viewport={"width":1285,"height":805},reduced_motion="reduce")
        page.on("pageerror",lambda e:errors.append(str(e)))
        t=clock()
        plugin.show()
        while not isinstance(packet:=events.get(timeout=5),dict):
            pass
        page.set_content(BRIDGE+packet["html"])
        shell=page.evaluate("""()=>({nav:!!document.querySelector('nav button'),content:!!document.querySelector('main')})""")
        assert shell["nav"] and shell["content"],shell
        return page,ms(t),t
    def prep(page):
        return page.evaluate("()=>pendingRequests.splice(0)")
    def submit(requests):
        views=[]
        for request in requests:
            if request.get("op")!="view": continue
            plugin.window._handle(dict(event="message",data=request))
            if request.get("op")=="view": views.append(request)
        return views
    def packet_for(seq,timeout=12):
        deadline=clock()+timeout
        scripts=[]
        while clock()<deadline:
            snippet=events.get(timeout=max(.1,deadline-clock()))
            if not isinstance(snippet,str) or not snippet.startswith("window.exd && window.exd._deliver("):continue
            data=json.loads(snippet[len("window.exd && window.exd._deliver("):-2])
            scripts.append(snippet)
            if data.get("seq")==seq:
                return scripts,data
        raise AssertionError(f"No reply for {seq}")
    def deliver(page,scripts):
        return page.evaluate("""lines=>{const t=performance.now();for(const s of lines)(0,eval)(s);
            return {bridgeMs:performance.now()-t,a:R?.a||null,total:typeof D==='undefined'?null:D?.total};}""",scripts)
    def roundtrip(page):
        views=submit(prep(page))
        assert views
        t=clock()
        scripts,data=packet_for(views[-1]["seq"])
        elapsed=ms(t)
        dom=deliver(page,scripts)
        assert not data.get("error"), data
        return elapsed,dom
    def clean(page):
        app=plugin.window
        page.evaluate("dispatchEvent(new Event('pagehide'))")
        state=page.evaluate("""()=>({views:views.size,positions:positions.size,photos:photos.size,
             available:availablePhotos.size,pending:pendingRequests.length})""")
        page.close()
        app._handle({"event":"closed"})
        return dict(js=state,window_released=plugin.window is None,registered=app.id in exd_webview._windows)
    p,shell,t=mount()
    cdp=p.context.new_cdp_session(p)
    cdp.send('Performance.enable')
    def mem():
        return [round(proc.memory_info().rss/1048576,1),round(cdp.send('Runtime.getHeapUsage')['usedSize']/1048576,1)]
    print('shell',shell,flush=True)
    rows=[]
    def visit(i,phase,initial=False):
        stats6.clear();obs.clear()
        before=clock()
        click=0 if initial else p.evaluate("""i=>{let t=performance.now();run('nav'+i);return performance.now()-t}""",i)
        requests=prep(p)
        sent=clock()
        views=submit(requests)
        assert views,(i,requests)
        req=views[-1]
        scripts,data=packet_for(req['seq'],900)
        recv=clock()
        if data.get('error'):raise RuntimeError(data['error'],req)
        js=p.evaluate("""lines=>{let t=performance.now();for(let x of lines)(0,eval)(x);
            let d=performance.now();document.body.offsetHeight;let l=performance.now();
            return [d-t,l-d,R?.a,D?.total,page,!!pendingView,document.querySelectorAll('*').length]}""",scripts)
        done=clock()
        assert js[2]==7 and js[4]==i and not js[5],js
        paint=p.evaluate("""()=>new Promise(resolve=>{let t=performance.now();requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(performance.now()-t)))})""")
        rss,heap=mem()
        st=obs.get('start',sent);end=obs.get('end',recv)
        totalSQL=sum(v[1] for v in stats6.values())
        top=sorted(stats6,key=lambda k:-stats6[k][1])[:6]
        r=dict(page=req['page'],i=i,phase=phase,click=click,queue=(st-sent)*1000,python=(end-st)*1000,sql=sum(v[0] for v in stats6.values()),sql_ms=totalSQL*1000,analytics=(end-st-totalSQL)*1000,encode=(recv-end)*1000,bytes=sum(len(s.encode()) for s in scripts),bridge=(done-recv)*1000-sum(js[:2]),js=js[0],layout=js[1],frames=paint,ready=(done-before)*1000,painted=(done-before)*1000+paint,rss=rss,heap=heap,total=js[3],nodes=js[6],unchanged=bool(data.get('unchanged')),top=[(k,stats6[k]) for k in top])
        rows.append(r)
        if args.stress and len(rows)%250==0:
            cdp.send('HeapProfiler.collectGarbage')
            print('retained',len(rows),mem(),cdp.send('Memory.getDOMCounters'),flush=True)
        if len(rows)<50 or len(rows)%50==0:
            print(len(rows),phase,i,req['page'],round(r['ready'],1),rss,heap,js[3],flush=True)
            (dest/'plans.json').write_text(json.dumps(plans,indent=1))
        with (dest/(args.tag+'.jsonl')).open('a') as f:f.write(json.dumps(r)+'\n')
    visit(0,'first',True)
    if args.interrupt:
        # A separate synthetic profile, deliberately cold for achievements.
        with connect(dbpath) as d:
            d.execute("delete from summary where key glob 'fast6:7:score:*'")
        d.close()
        def issue(action):
            p.evaluate("a=>run(a)",action)
            v=submit(prep(p));assert v,action
            return v[-1]
        def finish(q):
            scripts,reply=packet_for(q['seq'],90)
            assert not reply.get('error'),reply.get('error')
            deliver(p,scripts)
            assert p.evaluate('!pendingView && R.a===a')
        for action,to in [('nav17','nav0'),('nav15','nav8')]:
            q=issue(action)
            if action=='nav15':
                finish(q)
                q=issue('verifyDb')
            time.sleep(.6)
            assert plugin.reading
            t=clock()
            last=issue(to)
            finish(last)
            print('interrupt',action,to,ms(t),flush=True)
            assert p.evaluate('page')==int(to[3:])
            p.evaluate("s=>reply({seq:s,a:7,error:'stale'})",q['seq'])
            assert p.evaluate('page')==int(to[3:])
        finish(issue('nav15'))
        issue('verifyDb')
        time.sleep(.35)
        finish(issue('stopCheck'))
        print('check stopped',flush=True)
        for expression in ["a=8;run('nav0')","period='30';run('nav0')"]:
            p.evaluate("a=7;period='all';run('nav17')")
            submit(prep(p))
            time.sleep(.24)
            t=clock()
            p.evaluate(expression)
            finish(submit(prep(p))[-1])
            print('switched',expression,ms(t),p.evaluate('[a,R.a,D.total]'),flush=True)
        p.evaluate("period='all';a=7")
        for i in range(60):
            q=issue(('nav17','nav15','nav0','nav8')[i%4])
            assert plugin.views.qsize()<=1
            time.sleep((50+i%4*50)/1000)
        finish(q)
        print('60 switches OK',flush=True)
        # A real WAL writer commits separate batches while the reader navigates.
        def feed():
            st=module['Store'](str(dbpath))
            for k in range(25):
                st.add([module['event'](8,'u888','person','Fixture',100*k+j+1,1700000000+100*k+j,True,'text') for j in range(100)])
                time.sleep(.04)
            st.db.close()
        writer=threading.Thread(target=feed)
        writer.start()
        p.evaluate('a=8')
        for i in range(12):finish(issue('nav0' if i%2 else 'nav8'))
        writer.join()
        finish(issue('nav0'))
        assert p.evaluate('D.total')>5000
        print('concurrent import',p.evaluate('D.total'),flush=True)
        before=proc.cpu_times();io=proc.io_counters();base=mem();time.sleep(10)
        after=proc.cpu_times();io2=proc.io_counters()
        print('idle10s',round((after.user-before.user+after.system-before.system)*10,3),
              io2.read_bytes-io.read_bytes,io2.write_bytes-io.write_bytes,base,mem(),flush=True)
        clean(p);browser.close();plugin.on_plugin_unload()
        assert not errors,errors
        print('PASS')
        sys.exit(0)

    routes=[0,17,15,7,8,1,3,4,5,6,9,10,11,12,13,14,16,18,19,20,21]
    for i in routes[1:]:visit(i,'first')
    for _ in range(args.repeat):
        for i in routes:visit(i,'repeat')
    if args.stress:
        for i in [17,15]*100:visit(i,'hundred')
        rnd=random.Random(606)
        for _ in range(1000):visit(rnd.choice(routes),'random')
    cdp.send('HeapProfiler.collectGarbage')
    print('retained',mem(),cdp.send('Memory.getDOMCounters'),p.evaluate('[views.size,portraitNodes.size,positions.size]'),flush=True)
    print('errors',errors[:5],flush=True)
    clean(p);browser.close();plugin.on_plugin_unload()
    assert not errors

