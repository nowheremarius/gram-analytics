"""Chromium UI timings using the SDK Python modules and native bridge stub."""
import json, math, os, platform, queue, runpy, sqlite3, statistics, sys, tempfile, time, types
from pathlib import Path
from playwright.sync_api import sync_playwright
connect=sqlite3.connect
sqlite3.connect=lambda *a,**k:connect(*a,**{**k,'check_same_thread':False})

native=types.ModuleType('_extera')
sys.modules['_extera']=native
events=queue.Queue()
native.self_id=lambda:7
native.peer_info=lambda d:json.dumps(dict(type='user',name='Fixture '+str(d),bare_id=d,access_hash='1'))
native.run_on_main=lambda f,delay:f()
native.webview_eval=lambda id,s:events.put(s)
native.webview_open=lambda payload:events.put(json.loads(payload))
native.webview_close=lambda id:None
import _compat,extera_host
_compat.install()
module=runpy.run_path(sys.argv[1])
out={}

def summary(samples):
    ordered=sorted(samples)
    return dict(samples=[round(x,3) for x in samples],median=round(statistics.median(samples),3),p95=round(ordered[math.ceil(len(ordered)*.95)-1],3))

with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    extera_host.PLUGINS_DIR=tmp
    plugin=module['GramAnalytics']()
    plugin.id='gram_analytics'
    plugin.on_plugin_load()
    assert plugin.ready.wait(8)
    plugin.st.put('basic:7',False)
    plugin.st.put('welcome:7',True)
    plugin.st.put('inbox:7',dict(seenVersion=module['__version__']))
    now=int(time.time())
    plugin.st.add([module['event'](7,'u'+str(k%50+2),'person','Synthetic '+str(k%50+2),k+1,now-k*2500,k%3!=0,['text','voice','photo','video'][k%4],body='Synthetic fixture',ms=2400) for k in range(10000)])
    plugin.st.db.commit()
    plugin.show()
    html=events.get(timeout=5)['html']
    events.get(timeout=4);events.get(timeout=4)
    chrome=os.environ['CHROME_BIN']
    browser=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox'])
    out.update(version=module['__version__'],chrome=browser.version,python=platform.python_version())
    boot="""<script>
    window.queued=[];window.__benchmarkViews=0;window.longTasks=[];
    window.exd={send:x=>queued.push(x),onMessage:f=>window.handler=f,
      _deliver:x=>{if(x.data||x.reportShell||x.unchanged||x.issue)window.__benchmarkViews++;return window.handler(x)}};
    try{new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(x=>x.duration))).observe({entryTypes:['longtask']})}catch(e){}
    </script>"""
    def settle(page,start_count=0):
        until=time.monotonic()+12
        while time.monotonic()<until:
            for q in page.evaluate('queued.splice(0)'):
                if q.get('op') not in {'photos','visiblePortraits'}:
                    plugin.window._handle(dict(event='message',data=q))
            while not events.empty():
                e=events.get()
                if isinstance(e,str):page.evaluate(e)
            if page.evaluate("([n])=>Boolean(R && document.querySelector('section h1') && window.__benchmarkViews>=n)",[start_count]):
                return
            page.wait_for_timeout(3)
        raise RuntimeError('view delivery timeout')
    def frame(page):
        page.evaluate('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)))')
    shell=[];boots=[];transitions=[];long_tasks=[];heaps=[];idle=[]
    def metrics(cdp):
        return {m['name']:m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
    for _ in range(5):
        page=browser.new_page(viewport={'width':1285,'height':805},reduced_motion='reduce')
        cdp=page.context.new_cdp_session(page)
        cdp.send('Performance.enable')
        start=time.perf_counter()
        page.set_content(boot+html)
        shell.append((time.perf_counter()-start)*1e3)
        settle(page)
        frame(page)
        boots.append((time.perf_counter()-start)*1e3)
        if page.locator('dialog[open]').count():page.locator('dialog').evaluate('d=>d.close()')
        nav=[x for x in ('nav2','nav6','nav7','nav12','nav0') if page.locator(f'button[data-act="{x}"]').count()]
        for act in nav*2:
            n=page.evaluate('window.__benchmarkViews')
            start=time.perf_counter()
            page.locator(f'button[data-act="{act}"]').evaluate("b=>b.click()")
            if page.evaluate('queued.some(q=>q.op==="view")'):settle(page,n+1)
            frame(page)
            transitions.append((time.perf_counter()-start)*1e3)
        long_tasks.extend(page.evaluate('longTasks'))
        heaps.append(metrics(cdp)['JSHeapUsedSize']/1048576)
        start=metrics(cdp)['TaskDuration']
        page.wait_for_timeout(750)
        idle.append(max(0,metrics(cdp)['TaskDuration']-start)*1000)
        print('browser sample',_,len(nav)*2,flush=True)
        page.close()
    out.update(shell=summary(shell),ready=summary(boots),transitions=summary(transitions),long_tasks=long_tasks,js_heap_mib=summary(heaps),idle_task_ms_750=summary(idle))
    browser.close()
Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
