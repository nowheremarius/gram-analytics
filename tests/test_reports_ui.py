#!/usr/bin/env python3
"""Report browser/SDK transport integration on synthetic offline history."""
def main():
    import argparse,json,os,queue,runpy,sys,tempfile,time,types
    from pathlib import Path
    import sqlite3
    connect=sqlite3.connect
    sqlite3.connect=lambda *a,**k:connect(*a,**{**k,"check_same_thread":False})
    from playwright.sync_api import sync_playwright

    cli=argparse.ArgumentParser()
    cli.add_argument('plugin')
    cli.add_argument('output')
    cli.add_argument('--messages',type=int,default=20000)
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
    module=runpy.run_path(args.plugin)
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        extera_host.PLUGINS_DIR=tmp
        plugin=module['GramAnalytics']()
        plugin.id='gram_analytics'
        plugin.on_plugin_load()
        assert plugin.ready.wait(8)
        plugin.st.put('basic:7',False)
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


        def next_op(op):
            until=time.monotonic()+8
            while time.monotonic()<until:
                msg=page.evaluate('queued.shift()')
                if not msg:
                    page.wait_for_timeout(10)
                elif msg.get('op')==op:
                    return msg
            raise AssertionError(f'Expected {op}')

        def response(q, *, deliver=True):
            start=time.perf_counter_ns()
            plugin.window._handle(dict(event='message',data=q))
            while True:
                code=events.get(timeout=30)
                if isinstance(code,str) and ('_deliver' in code or 'receive' in code):
                    break
            transit=(time.perf_counter_ns()-start)/1e6
            js=time.perf_counter_ns()
            if deliver:
                page.evaluate(code)
                page.evaluate('document.body.getBoundingClientRect().height')
            return code,round(transit,2),round((time.perf_counter_ns()-js)/1e6,2)

        def view():
            return response(next_op('view'))
        def action(name):
            page.locator(f'[data-act="{name}"]').last.click()

        view()
        t=time.perf_counter_ns()
        action('nav7')
        _,shell_ms,shell_render=view()
        shell_ui=(time.perf_counter_ns()-t)/1e6
        assert page.evaluate('R.reportShell') and page.locator('section canvas').count()==0
        records=[]
        for mode in ('annual','period','friend','pass'):
            action('card-'+mode)
            view()
            if mode=='friend':
                picker=page.locator('#friend')
                other=picker.locator('option').nth(1).get_attribute('value')
                picker.select_option(other)
                view()
                assert page.locator('#friend').input_value()==other
            if mode in ('period','pass'):
                period=page.locator('#period')
                if period.count() and period.locator('option[value="7"]').count():
                    period.select_option('7')
                    view()
            assert page.locator('section canvas').count()==0
            action('generateReport')
            request=next_op('view')
            assert request.get('reportMode')==mode,request
            code,backend,render_ms=response(request)
            assert page.locator('section canvas').count()==1,(mode,errors)
            pixels=page.locator('section canvas').evaluate("c=>c.getContext('2d').getImageData(0,0,120,120).data.some(v=>v>90)")
            assert pixels,mode
            if mode=='friend':
                assert page.locator('#friend option').count()==100
            page.locator('section canvas').scroll_into_view_if_needed()
            page.screenshot(path=out/(mode+'-report.png'))
            result=dict(report=mode,backend_transport_ms=backend,render_bridge_and_layout_ms=render_ms,exports=[])
            for kind in ('png','pdf','multipage','builder-png','builder-pdf') if mode!='pass' else ('png','pdf','builder-png','builder-pdf'):
                start=time.perf_counter_ns()
                if kind.startswith('builder-'):
                    action('makeReport')
                    op=kind.split('-')[1]
                    page.select_option('#composeFormat',op)
                    action('sendComposition')
                elif kind=='multipage':
                    action('buildPdf')
                    assert page.locator('#reportList .item').count()>1
                    action('sendPdf')
                    op='pdf'
                else:
                    action(kind);op=kind
                q=next_op(op)
                before=set(Path(plugin.folder).glob('Gram-*.'+op))
                response(q)
                paths=set(Path(plugin.folder).glob('Gram-*.'+op))-before
                assert len(paths)==1,(mode,kind,paths)
                data=paths.pop().read_bytes()
                assert data.startswith(b'\x89PNG\r\n\x1a\n' if op=='png' else b'%PDF')
                if kind.startswith('builder-'):
                    action('makeReport')
                    op=kind.split('-')[1]
                    page.select_option('#composeFormat',op)
                    action('sendComposition')
                elif kind=='multipage': assert data.count(b'/Type /Page ')>1
                result['exports'].append(dict(format=kind,bytes=len(data),ms=round((time.perf_counter_ns()-start)/1e6,2)))
            records.append(result)

        # Delay real worker output, with no network and no avatar replies.
        action('card-friend');view()
        action('generateReport')
        slow=next_op('view')
        late,_,_=response(slow,deliver=False)
        page.locator('[data-act=stopReport]').wait_for(state='visible')
        page.screenshot(path=out/'report-loading.png')
        action('stopReport');view()
        page.evaluate(late)
        assert page.locator('section canvas').count()==0 and page.evaluate('R.reportShell')
        action('generateReport')
        fail=next_op('view')
        page.evaluate('r=>reply(r)',dict(seq=fail['seq'],a=7,error='TimeoutError'))
        assert page.locator('section canvas').count()==0
        page.screenshot(path=out/'report-timeout.png')
        if page.locator('[data-act=refresh]').count():
            action('refresh');view()
            if not page.locator('section canvas').count():
                action('generateReport');view()
        assert page.locator('section canvas').count()==1
        assert not errors,errors
        page.set_viewport_size({'width':800,'height':600})
        page.evaluate("cfg.lang='en';cfg.theme='light';render()")
        page.locator('section canvas').scroll_into_view_if_needed()
        page.screenshot(path=out/'friend-report-en-light-narrow.png')
        assert page.evaluate("document.querySelector('section').scrollWidth <= document.querySelector('section').clientWidth+2")
        print(json.dumps(dict(shell_backend_ms=shell_ms,shell_render_ms=shell_render,shell_click_ui_ms=round(shell_ui,2),reports=records,cancel_late_error_retry='PASS'),indent=2))
        plugin.on_plugin_unload()


if __name__=="__main__":
    main()
