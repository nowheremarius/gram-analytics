#!/usr/bin/env python3
"""Chromium UI check against the assembled plugin and desktop SDK stub, no Telegram."""
import argparse,hashlib,json,os,queue,runpy,sys,tempfile,time,types
from pathlib import Path
import sqlite3
connect=sqlite3.connect
sqlite3.connect=lambda *a,**k:connect(*a,**{**k,"check_same_thread":False})
from playwright.sync_api import sync_playwright

cli=argparse.ArgumentParser()
cli.add_argument('plugin')
cli.add_argument('output')
cli.add_argument('--baseline',action='store_true')
cli.add_argument('--overview',action='store_true')
cli.add_argument('--nested',action='store_true')
cli.add_argument('--only-width',type=int)
cli.add_argument('--only-nav')
cli.add_argument('--friend-only',action='store_true')
cli.add_argument('--layout-matrix',action='store_true')
cli.add_argument('--messages',type=int,default=10000)
args=cli.parse_args()
out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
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
plugin_sha256=hashlib.sha256(Path(args.plugin).read_bytes()).hexdigest()
module=runpy.run_path(args.plugin)
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    extera_host.PLUGINS_DIR=tmp
    plugin=module['GramAnalytics']()
    plugin.id='gram_analytics'
    plugin.on_plugin_load()
    assert plugin.ready.wait(8)
    plugin.st.put('basic:7',(args.baseline or args.overview))
    plugin.st.put('welcome:7',True)
    for i in range(0,args.messages,8000):
        now=int(time.time())
        plugin.st.add([module['event'](7,'u'+str(k%100+10),'person',('Очень длинное имя синтетического собеседника Long fixture contact '+str(k%100))*2 if k%16==0 else 'Contact '+str(k%100),k+1,now-k*12600,k%3!=0,['text','voice','photo','video'][k%4],body='Synthetic fixture',ms=2400) for k in range(i,min(i+8000,args.messages))])
    plugin.st.db.commit()
    plugin.show()
    html=events.get(timeout=5)['html']
    events.get(timeout=4); events.get(timeout=4)
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1285,'height':805},reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content('<script>window.queued=[];window.exd={send:x=>queued.push(x),onMessage:f=>window.handler=f,_deliver:x=>window.handler(x)}</script>'+html)

    def settle(timeout=15, wait_result=False):
        start=time.monotonic()
        last=start
        while time.monotonic()-start<timeout:
            if page.evaluate('queued.length'):
                q=page.evaluate('queued.shift()')
                if q.get('op') not in {'photos','visiblePortraits'}:
                    plugin.window._handle(dict(event='message',data=q))
                    last=time.monotonic()
            while not events.empty():
                s=events.get()
                if isinstance(s,str):
                    page.evaluate(s)
                    last=time.monotonic()
            if time.monotonic()-last>.30 and page.evaluate('Boolean(R) && '+('!pendingView' if wait_result else 'true')):
                break
            page.wait_for_timeout(20)

    settle()
    if page.locator('dialog[open]').count():
        page.locator('dialog').screenshot(path=out/'welcome.png')
        page.evaluate("document.querySelector('dialog').close()")
    page.evaluate("""()=>{cfg.lang='ru';cfg.theme='dark';skin.color='violet';render()}""")
    if (args.baseline or args.overview):
        page.evaluate("""()=>{page=0;scope='person';cfg.lang='ru';cfg.theme='dark';render()}""")
    data=[]
    configs=[(1285,805,'ru','dark',1),(1275,754,'ru','dark',1)] if (args.baseline or args.overview) else [
        (1285,805,'ru','dark',1),(1275,754,'ru','dark',1),(800,600,'en','light',1),
        (1024,768,'ru','graphite',1.25),(1280,720,'en','dark',1.5),
        (1366,768,'ru','dark',1.75),(1440,900,'en','light',2),
        (1920,1080,'ru','light',1),(2560,1440,'en','dark',1)]
    def check(stem):
        states=[]
        for fraction,label in [(0,'top'),(.5,'mid'),(1,'bottom'),(0,'back')]:
            info=page.evaluate("""fraction=>{
                const s=document.querySelector('section');
                s.scrollTop=fraction*(s.scrollHeight-s.clientHeight);
                const rr=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom};};
                const overlap=(r,t)=>Math.min(r.right,t.right)-Math.max(r.x,t.x)>1&&Math.min(r.bottom,t.bottom)-Math.max(r.y,t.y)>1;
                const widgets=[...s.querySelectorAll('.board>.widget')], panels=widgets.flatMap(w=>[...w.children].filter(e=>e.matches('article')));
                const boxPairs=panels.flatMap((a,i)=>panels.slice(i+1).filter(b=>overlap(rr(a),rr(b))).map(b=>[a.querySelector('h2')?.textContent,b.querySelector('h2')?.textContent]));
                const escapes=widgets.flatMap(w=>[...w.children].filter(e=>rr(e).bottom>rr(w).bottom+1).map(e=>e.querySelector('h2')?.textContent));
                let horizontal=0;
                for(const e of s.querySelectorAll('*')) if(e.clientWidth && e.scrollWidth>e.clientWidth+2 && ['auto','scroll'].includes(getComputedStyle(e).overflowX)){
                    e.scrollLeft=e.scrollWidth-e.clientWidth;if(e.scrollLeft>0)horizontal++;e.scrollLeft=0;
                }
                return {label:document.querySelector('h1')?.textContent,actualLang:cfg.lang,actualTheme:cfg.theme,pending:pendingView,pos:s.scrollTop,max:s.scrollHeight-s.clientHeight,wide:s.scrollWidth-s.clientWidth,root:document.documentElement.scrollWidth-innerWidth,horizontal,boxPairs,escapes};
            }""",fraction)
            states.append(info)
            if label!='back' and (label=='top' or info['max']>0):
                page.screenshot(animations='disabled',path=out/f'{stem}-{label}.png')
        return states

    if args.nested: configs=[(1285,805,'ru','dark',1),(800,600,'en','light',1)]
    if args.only_width: configs=[item for item in configs if item[0]==args.only_width]
    for idx,(width,height,lang,theme,scale) in enumerate(configs):
        page.set_viewport_size({'width':width,'height':height})
        page.evaluate("""([lang,theme,scale])=>{cfg.lang=lang;cfg.theme=theme;document.body.style.zoom=scale;render()}""",[lang,theme,scale])
        if args.layout_matrix:
            density=['normal','dense','large'][idx%3]
            basic=idx%2==0
            page.evaluate("""([lang,theme,scale,density,basic])=>{
                page=0;cfg.lang=lang;cfg.theme=theme;skin.size=density;R.basic=basic;
                document.body.style.zoom=scale;render()
            }""",[lang,theme,scale,density,basic])
            case=f'{width}x{height}-{lang}-{theme}-{scale}-{density}-'+('basic' if basic else 'advanced')
            data.append(dict(case=case,states=check(case)))
            (out/'matrix.partial.json').write_text(json.dumps(dict(sha256=plugin_sha256,messages=args.messages,cases=data,errors=errors),ensure_ascii=False,indent=2))
            continue
        nav=['nav0'] if (args.baseline or args.overview) else page.locator('nav button[data-act^=nav]').evaluate_all('(els)=>els.map(e=>e.dataset.act)')
        if args.nested: nav=[act for act in nav if act in {'nav7','nav8','nav17','nav3','nav11','nav12'}]
        if args.only_nav: nav=[act for act in nav if act in args.only_nav.split(',')]
        def nested(case,act):
            el=page.locator(f'[data-act="{act}"]:visible').first
            if not el.count():
                return False
            el.click(timeout=10000)
            settle(wait_result=act=='generateReport')
            if not page.locator('dialog[open]').count():
                page.evaluate("([lang,theme])=>{if(cfg.lang!==lang||cfg.theme!==theme){cfg.lang=lang;cfg.theme=theme;render()}}",[lang,theme])
            if page.locator('dialog[open]').count():
                page.locator('dialog').screenshot(path=out/f'{case}-{act}.png')
                page.evaluate("document.querySelector('dialog').close()")
            else:
                data.append(dict(case=case+'-'+act,states=check(case+'-'+act)))
            return True
        for act in nav:
            page.evaluate('act=>run(act)',act)
            settle(wait_result=True)
            if not page.locator('dialog[open]').count():
                page.evaluate("([lang,theme])=>{if(cfg.lang!==lang||cfg.theme!==theme){cfg.lang=lang;cfg.theme=theme;render()}}",[lang,theme])
            if page.locator('dialog[open]').count():
                page.evaluate("document.querySelector('dialog').close()")
            if args.baseline or args.overview: page.evaluate("()=>{skin.color='violet';scope='person';render()}")
            case=f'{width}x{height}-{lang}-{theme}-{scale}-{act}'
            data.append(dict(case=case,states=check(case)))
            if args.nested and act in {'nav11','nav12'}:
                try:
                    if act=='nav12':
                        for layout in ('radial','free','orbital'):
                            page.select_option('#orbitMode',layout,timeout=5000)
                            page.wait_for_timeout(180)
                            assert page.locator('#orbit svg').count()
                            data.append(dict(case=case+'-'+layout,states=check(case+'-'+layout)))
                        page.fill('#orbitFind','Contact 1',timeout=5000)
                        node=page.locator('#orbit g[data-id]').first
                        if node.count():
                            node.focus()
                            page.keyboard.press('Enter')
                        data.append(dict(case=case+'-find-contact',states=check(case+'-find-contact')))
                    else:
                        page.select_option('#raceTop','5',timeout=5000)
                        page.select_option('#raceUnit','week',timeout=5000)
                        page.select_option('#raceMetric','2',timeout=5000)
                        page.locator('[data-act=raceLast]').click(timeout=5000)
                        data.append(dict(case=case+'-weekly-top5-last',states=check(case+'-weekly-top5-last')))
                    page.locator('.graphExpand').first.click(timeout=5000)
                    page.wait_for_function("Boolean(document.fullscreenElement||document.querySelector('.graphExpanded'))",timeout=4000)
                    page.screenshot(path=out/f'{case}-fullscreen.png')
                    page.keyboard.press('Escape')
                    page.wait_for_function("!document.fullscreenElement&&!document.querySelector('.graphExpanded')",timeout=4000)
                except Exception as exc: errors.append(f'{case}: graph controls: {str(exc).splitlines()[0]}')
            if args.nested:
                commands={
                  'nav7':['card-annual','generateReport','png','pdf','card-period','generateReport','png','pdf','card-friend','generateReport','png','pdf','card-pass','generateReport','png','pdf'],
                  'nav8':([f'prefsGroup{i}' for i in range(11)] if width>900 else (['prefsBack'] if page.locator('[data-act=prefsBack]:visible').count() else [])+[v for i in range(11) for v in (f'prefsGroup{i}','prefsBack')]),
                  'nav17':['goalSubpageawards','awardCategorysocial','achFilteryes','goalSubpagemine','addgoals'],
                  'nav3':[]
                }
                if args.friend_only and act=='nav7': commands[act]=['card-friend','generateReport','png','pdf']
                for i,command in enumerate(commands.get(act,[])):
                    try:
                        if not nested(case+f'-{i}',command): errors.append(f'{case}: {command} not available')
                    except Exception as exc: errors.append(f'{case}: {command}: {str(exc).splitlines()[0]}')
            (out/'matrix.partial.json').write_text(json.dumps(dict(sha256=plugin_sha256,messages=args.messages,cases=data,errors=errors,exports=[dict(name=f.name,size=f.stat().st_size,magic=f.read_bytes()[:8].hex()) for f in Path(tmp).rglob('*') if f.suffix in {'.png','.pdf'}]),ensure_ascii=False,indent=2))
    (out/'matrix.json').write_text(json.dumps(dict(sha256=plugin_sha256,messages=args.messages,cases=data,errors=errors,exports=[dict(name=f.name,size=f.stat().st_size,magic=f.read_bytes()[:8].hex()) for f in Path(tmp).rglob('*') if f.suffix in {'.png','.pdf'}]),ensure_ascii=False,indent=2))
    print(len(data),'cases',errors)


    browser.close()
    plugin.on_plugin_unload()

