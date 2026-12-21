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
sqlite3.connect=lambda *a,**k:connect(*a,**{**k,"check_same_thread":False})
cli=argparse.ArgumentParser()
cli.add_argument("plugin")
cli.add_argument("output")
cli.add_argument("--messages",type=int,default=10000)
cli.add_argument("--transitions",type=int,default=1000)
cli.add_argument("--routes",default="0,1,3,4,5,6,7,9,13,18",help="comma-separated stable route indices")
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
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    extera_host.PLUGINS_DIR=tmp
    plugin=module["GramAnalytics"]()
    plugin.id="gram_analytics"
    plugin.on_plugin_load()
    assert plugin.ready.wait(8)
    for account in (7,8):
        plugin.st.put("basic:"+str(account),False)
        plugin.st.put("welcome:"+str(account),True)
    end=int(time.time())-60
    expected={7:args.messages,8:211}
    for account,n in expected.items():
        for i in range(0,n,8000):
            plugin.st.add([module["event"](account,("g" if k%5==0 else "u")+str(k%100+10),
                "group" if k%5==0 else "person",f"Account{account} Contact{k%100:02}",k+1,
                end-k*1900,k%3!=0,["text","voice","photo","video"][k%4],body="Synthetic performance fixture",ms=2400)
                for k in range(i,min(i+8000,n))])
    plugin.st.db.commit()
    result=dict(messages=expected,plugin=Path(args.plugin).name,size=len(plugin_bytes),sha256=hashlib.sha256(plugin_bytes).hexdigest())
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
    latency,dom=roundtrip(p)
    assert dom["a"]==7 and dom["total"]==expected[7],dom
    result["cold"]=dict(shell_ms=shell,summary_ms=ms(t),local_api_wait_ms=latency,dom_ms=round(dom["bridgeMs"],2))
    result["cold_cleanup"]=clean(p)
    p,shell,t=mount()
    latency,dom=roundtrip(p)
    result["reopen"]=dict(shell_ms=shell,summary_ms=ms(t),local_api_wait_ms=latency,dom_ms=round(dom["bridgeMs"],2))
    cdp=p.context.new_cdp_session(p)
    cdp.send("Performance.enable")
    def metrics():
        return {x["name"]:x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
    before=metrics()
    assert dom["total"]==expected[7]
    pages=list(map(int,args.routes.split(",")))
    person_count=args.messages-(args.messages+4)//5
    media_count=args.messages-(args.messages+3)//4
    progress=[0]
    def bridge(source, requests):
        views=submit(requests)
        packets=packet_for(views[-1]["seq"])[0]
        progress[0]+=1
        if progress[0]%100==0:
            print(f"SDK replies sent: {progress[0]}/{args.transitions}",flush=True)
        return packets
    p.expose_binding("sendForTest",bridge)
    stress= p.evaluate("""async ({count,pages,expected,person,media})=>{
        const begin=performance.now(),durations=[],api=[],doms=[],clicks=[];
        let cached=0;
        for(let i=0;i<count;i++){
          const which=pages[i%pages.length],start=performance.now();
          run('nav'+which);
          if(!pendingView&&R)cached++;
          clicks.push(performance.now()-start);
          const request=window.pendingRequests.splice(0);
          if(!request.some(q=>q.op==='view'))throw Error('Missing view request at '+i);
          const send=performance.now();
          const packets=await window.sendForTest(request);
          const arrived=performance.now();
          for(const s of packets)(0,eval)(s);
          const shown=performance.now();
          api.push(arrived-send);doms.push(shown-arrived);
          if(!R||R.a!==7||page!==which||which!==7&&D.total!==(which===5?media:which===9?person:expected))
            throw Error('Wrong content '+JSON.stringify({i,which,page,total:D?.total,owner:R?.a}));
          if((i<10||i%50===0)&&!document.querySelector('section article,section .empty,section canvas'))
            throw Error('Missing visible content '+which);
          durations.push(performance.now()-start);
        }
        return {durations,api,doms,clicks,cached,seconds:(performance.now()-begin)/1000};
    }""",dict(count=args.transitions,pages=pages,expected=args.messages,person=person_count,media=media_count))
    for k in ("durations","api","doms","clicks"):
        stress[k]=[round(x,2) for x in stress[k]]
    result["stress"]=dict(count=args.transitions,confirmed_ready_cache=stress["cached"],
        total_seconds=round(stress["seconds"],2),routes=pages,loop_ms=stats(stress["durations"]) if args.transitions else {},
        sdk_bridge_api_wait_ms=stats(stress["api"]) if args.transitions else {},
        navigation_click_ms=stats(stress["clicks"]) if args.transitions else {},
        answer_dom_ms=stats(stress["doms"]) if args.transitions else {})
    result["stress"]["dom_samples"]=p.evaluate("""()=>{const obs=perfMarks.answers;return {answers:obs.length,unchanged:obs.filter(x=>x.unchanged).length}}""")
    # A real SDK reply for account 7 is retained; after selecting 8 deliberately deliver it late.
    p.evaluate("()=>{run('nav0');load(true)}")
    v=submit(prep(p))[-1]
    stale,_=packet_for(v["seq"])
    p.select_option("#account","8")
    _,isolated=roundtrip(p)
    after_stale=deliver(p,stale)
    assert isolated["a"]==after_stale["a"]==8 and after_stale["total"]==expected[8],(isolated,after_stale)
    assert p.locator("section").get_by_text("Account7 Contact",exact=False).count()==0
    result["account_isolation"]=dict(previous=7,current=8,expected=expected[8],observed=after_stale["total"],stale_rejected=True)
    p.select_option("#account","7")
    roundtrip(p)
    # As above, delay an actual all-history reply until the 7-day filtered answer has rendered.
    p.evaluate("()=>{period='all';load(true)}")
    v=submit(prep(p))[-1]
    stale,_=packet_for(v["seq"])
    p.evaluate("()=>{period='7';load()}")
    _,filtered=roundtrip(p)
    after_stale=deliver(p,stale)
    assert after_stale["total"]==filtered["total"]<expected[7],(filtered,after_stale)
    result["filter_race"]=dict(expectedDays=7,filtered_count=filtered["total"],stale_rejected=True)
    p.evaluate("()=>{period='all';run('nav0');load(true)}")
    roundtrip(p)
    database=plugin.st.db
    overview=database.execute("select payload from summary where key='overview:7'").fetchone()
    if overview:
        database.execute("update summary set payload='[broken' where key='overview:7'")
        database.commit()
    result["before_close_memory"]={k:metrics().get(k) for k in ("JSHeapUsedSize","Nodes","Documents")}
    first=metrics()
    p.wait_for_timeout(1000)
    second=metrics()
    result["idle_1s"]={k:round((second.get(k,0)-first.get(k,0))*1000,3) for k in ("TaskDuration","ScriptDuration","LayoutDuration")}
    result["animation_frame_probe"]=p.evaluate("""()=>new Promise(resolve=>{let t=[],start=performance.now();
       function frame(now){t.push(now);if(now-start<1000)requestAnimationFrame(frame);
       else{let delta=t.slice(1).map((n,i)=>n-t[i]);resolve({frames:t.length,
       meanIntervalMs:(t.at(-1)-t[0])/Math.max(1,t.length-1),maxIntervalMs:Math.max(...delta)})}}requestAnimationFrame(frame)})""")
    result["memory_start"]={k:before.get(k) for k in ("JSHeapUsedSize","Nodes","Documents")}
    long_tasks=p.evaluate("perfMarks.long")
    result["long_tasks"]=dict(count=len(long_tasks),stats=stats(long_tasks) if long_tasks else {})
    result["cleanup"]=clean(p)
    # Discard the in-memory reader cache by unloading and recreating the plugin in the same temporary profile.
    plugin.on_plugin_unload()
    result["threads_stopped"]=not plugin.worker.is_alive() and not plugin.reader_thread.is_alive()
    plugin=module["GramAnalytics"]()
    plugin.id="gram_analytics"
    plugin.on_plugin_load()
    assert plugin.ready.wait(8)
    p,shell,t=mount()
    latency,dom=roundtrip(p)
    assert dom["total"]==expected[7],dom
    result["persistent_overview"]=dict(corruption_injected=bool(overview),summary_ms=ms(t),expected=expected[7],
      observed=dom["total"],valid_replacement=bool(overview and database is not plugin.st.db and
      (plugin.st.db.execute("select json_valid(payload) from summary where key='overview:7'").fetchone() or [0])[0]))
    result["last_cleanup"]=clean(p)
    plugin.on_plugin_unload()
    result["browser_errors"]=errors
    browser.close()
    Path(args.output).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
