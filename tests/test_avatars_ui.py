"""Run explicitly with the Desktop SDK and CHROME_BIN. All people, JPEGs and RPCs are fixtures."""
import base64,json,os,queue,runpy,sys,tempfile,time,types
from pathlib import Path

def main():
    from playwright.sync_api import sync_playwright
    path=Path(sys.argv[1]); before='beta.3' in path.name
    native=types.ModuleType('_extera');sys.modules['_extera']=native
    events=queue.Queue();active=[7]
    native.self_id=lambda:active[0]
    native.peer_info=lambda d:json.dumps(dict(type='user',name='Test '+str(d),bare_id=d,access_hash='1'))
    native.run_on_main=lambda f,delay:f()
    native.webview_eval=lambda ident,s:events.put(s)
    native.webview_open=lambda payload:events.put(json.loads(payload))
    native.webview_close=lambda ident:None
    import _compat,extera_host
    _compat.install()
    m=runpy.run_path(str(path));tl=m['TLRPC'];calls=[];delayed=[]
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        extera_host.PLUGINS_DIR=tmp
        folder=Path(tmp)/'.data'/'gram_analytics';folder.mkdir(parents=True)
        st=m['Store'](str(folder/'analytics.db'));now=int(time.time())
        for a in (7,8):
            st.add([m['event'](a,'u'+str(10+i%75),'person','Fixture '+str(i%75),i+1,now-480*i,i%2,'text','x') for i in range(1000)])
            with st.db:st.put('welcome:'+str(a),True)
        st.db.close()
        browser=pw.chromium.launch(executable_path=os.environ['CHROME_BIN'])
        pg=browser.new_page(viewport=dict(width=1024,height=768))
        jpg=base64.b64decode(pg.evaluate("()=>{const c=document.createElement('canvas');c.width=c.height=16;return c.toDataURL('image/jpeg').split(',')[1]}"))
        waiting=[False]
        def send(req,callback):
            typ=type(req).__name__;calls.append(typ)
            if typ=='TL_messages_getPeerDialogs':
                users=[tl.TL_user(id=x.peer.user_id,first_name='Test',access_hash=1,photo=tl.TL_userProfilePhoto(photo_id=9000+x.peer.user_id,dc_id=2)) for x in req.peers if getattr(x.peer,'user_id',None)]
                value=types.SimpleNamespace(users=users,chats=[])
            elif typ=='TL_help_getNearestDc':value=tl.TL_nearestDc(this_dc=2,nearest_dc=2)
            elif typ=='TL_upload_getFile':value=tl.TL_upload_file(bytes=jpg)
            else:raise AssertionError(typ)
            if waiting[0]:delayed.append((callback,value))
            else:callback(value,None)
            return 1
        g=m['GramAnalytics']();g.id='gram_analytics';g._pump_photo.__globals__['send_request']=send
        g.on_plugin_load()
        assert g.ready.wait(8)
        def mount():
            g.show();html=events.get(timeout=5)['html']
            events.get(timeout=2);events.get(timeout=2)
            pg.set_content('<script>window.cmds=[];window.exd={send:x=>cmds.push(x),onMessage:f=>window.replyFn=f,_deliver:x=>replyFn(x)}</script>'+html)
        def step():
            for q in pg.evaluate('cmds.splice(0)'):g.window._handle(dict(event='message',data=q))
            while not events.empty():
                e=events.get()
                if isinstance(e,str):pg.evaluate(e)
            pg.wait_for_timeout(25)
        def until(cond,timeout):
            t=time.monotonic()
            while time.monotonic()-t<timeout:
                step()
                if cond():return 1000*(time.monotonic()-t)
            return None
        mount()
        assert until(lambda:pg.evaluate("!!R&&!pendingView"),10)
        assert not pg.locator('dialog[open]').count()
        pg.evaluate("run('nav3')")
        assert until(lambda:pg.locator('tr[data-id]').count()>0,10)
        count=lambda:pg.locator('.portrait img').count()
        needed=pg.evaluate("""()=>{let r=document.querySelector('section').getBoundingClientRect(),t=document.querySelector('.table').getBoundingClientRect();return [...document.querySelectorAll('tr .portrait')].filter(e=>{let b=e.getBoundingClientRect();return b.bottom>Math.max(r.top,t.top)&&b.top<Math.min(r.bottom,t.bottom)}).map(e=>e.dataset.photo)}""")
        wanted=list(dict.fromkeys(needed))
        t=time.monotonic()
        first=until(lambda:count()>0,3.0 if before else 12)
        allms=until(lambda:pg.evaluate('ids=>ids.every(id=>photos.has(id))',wanted),.2 if before else 45)
        total=(time.monotonic()-t)*1000
        result=dict(version=path.name,visible_ids=len(wanted),first_ms=first,visible_filled_ms=None if allms is None else round(total,1),requests={k:calls.count(k) for k in set(calls)})
        if before:
            assert first is None and not calls
        else:
            assert first is not None and allms is not None and len(wanted)>0,(result,pg.evaluate('[lastWanted,photoOwner,a]'),g.failure)
            waiting[0]=True
            pg.evaluate("()=>{let t=document.querySelector('.table');t.scrollTop=t.scrollHeight;t.dispatchEvent(new Event('scroll'))}")
            assert until(lambda:bool(delayed),8),calls
            active[0]=8
            pg.select_option('#account','8')
            assert until(lambda:pg.evaluate("a===8&&R.a===8&&!pendingView"),8)
            for cb,value in delayed[:]:cb(value,None)
            delayed.clear()
            for _ in range(8):step()
            assert pg.evaluate('!photos.size'),(g.visible,g.photos[0])
            result['obsolete_response_rejected']=True
            pg.evaluate("run('privacy')")
            assert until(lambda:pg.evaluate('privacy&&!pendingView'),8)
            assert not pg.locator('.portrait').count()
            result['private_no_portraits']=True
        g.on_plugin_unload();browser.close()
        print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
