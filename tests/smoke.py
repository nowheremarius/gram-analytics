"""Run with the desktop exteraGram compatibility modules on PYTHONPATH. Uses a test native adapter, no account."""
from pathlib import Path
import tempfile, types, sys, runpy, json, time, queue
from playwright.sync_api import sync_playwright
native=types.ModuleType('_extera')
sys.modules['_extera']=native
native.self_id=lambda:7
native.peer_info=lambda d:json.dumps(dict(type='user',name='<img src=x> Test' if d==10 else 'Contact '+str(d),bare_id=d,access_hash='1'))
native.run_on_main=lambda f,delay:f()
events=queue.Queue()
native.webview_eval=lambda id,s:events.put(s)
native.webview_open=lambda payload:events.put(json.loads(payload))
native.webview_close=lambda id:None
import _compat,extera_host,metadata_parser,plugin_guard
_compat.install()
path=str(Path(__file__).resolve().parents[1]/'dist'/'Gram Analytics 2.0.0.plugin')
assert metadata_parser.read_metadata(path)['id']=='gram_analytics'
scan=plugin_guard.scan(path)
print('scan',scan['findings'],scan['endpoints'])
assert not scan['findings']
module=runpy.run_path(path)
import tl_runtime
tl=module['TLRPC']
req=tl.TL_messages_getHistory(peer=tl.TL_inputPeerSelf(),limit=100)
assert tl_runtime.serialize(req)[:4].hex()=='c5e62344'
m=tl.TL_message(id=10,date=int(time.time()),out=True,message='test',media=tl.TL_messageMediaDocument(document=tl.TL_document(size=51,attributes=[tl.TL_documentAttributeAudio(voice=True,duration=4)])))
assert module['history_event'](7,('u2','person','Test'),m)[5]=='voice'
sample_msg=tl.TL_message(id=15,date=int(time.time()),out=True,from_id=tl.TL_peerUser(user_id=21),
    media=tl.TL_messageMediaDocument(document=tl.TL_document(id=44,attributes=[
        tl.TL_documentAttributeSticker(stickerset=tl.TL_inputStickerSetID(id=88))])),
    reactions=tl.TL_messageReactions(results=[tl.TL_reactionCount(reaction=tl.TL_reactionEmoji(emoticon='🔥'),count=5,chosen_order=0)]))
extra=module['history_event'](7,('g2','group','Test'),sample_msg).details
assert extra[:3]==(21,44,88) and json.loads(extra[3])==[['🔥',5,1]]
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,sync_playwright() as pw:
    extera_host.PLUGINS_DIR=tmp
    plugin=module['GramAnalytics']()
    plugin.id='gram_analytics'
    plugin.on_plugin_load()
    plugin.show()
    html=events.get(timeout=4)['html']
    mount=events.get(timeout=4)
    events.get(timeout=4)
    assert extera_host._menu_items
    import os
    browser=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if os.environ.get('CHROME_BIN') else {'channel':'msedge'}),headless=True)
    page=browser.new_page(viewport=dict(width=1280,height=800))
    fallback=browser.new_page()
    fallback.evaluate("window.chrome ||= {}; window.chrome.webview={postMessage:s=>window.sent=JSON.parse(s)}")
    fallback.evaluate(mount)
    assert fallback.evaluate("window.sent.data.op")=='view'
    fallback.close()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.set_default_timeout(12000)
    page.set_content('<script>window.exd={send:x=>{if(x.op==="visiblePhotos")window.lastPortraitRequest=x;else window.command=x},onMessage:f=>window.handler=f,_deliver:x=>window.handler(x)}</script>'+html)
    def respond():
        q=page.evaluate('window.command')
        plugin.window._handle(dict(event='message',data=q))
        deadline=time.monotonic()+10
        while True:
            code=events.get(timeout=max(.1,deadline-time.monotonic()))
            page.evaluate(code)
            assert not errors,errors
            # A previous route may have queued a separate photo-owner notice.
            # Dispatch it, but do not mistake it for the active view result.
            if q.get('op')!='view':
                break
            payload=json.loads(code.removeprefix('window.exd && window.exd._deliver(').removesuffix(');'))
            if payload.get('seq')==q.get('seq'):
                assert not payload.get('error'),payload
                break
            assert time.monotonic()<deadline, q
    respond()
    assert page.locator('.empty').count()
    assert page.locator('#wizard').is_visible()
    for width,height in [(800,600),(1920,1080),(2560,1440),(1280,800)]:
        page.set_viewport_size(dict(width=width,height=height))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth && document.querySelector("dialog").scrollWidth<=document.querySelector("dialog").clientWidth+1')
    page.screenshot(path=str(Path(sys.argv[1]).with_name('welcome.png')) if len(sys.argv)>1 else None)
    page.select_option('#wMode','select')
    assert page.locator('#wSelect').is_visible()
    page.select_option('#wDepth','range')
    assert page.locator('#wDates').is_visible()
    page.select_option('#wTheme','light')
    assert page.evaluate("document.documentElement.className==='light'")
    page.select_option('#wColor','rose')
    assert page.evaluate("document.documentElement.style.getPropertyValue('--accent')===palette.rose[1]")
    page.fill('#include','u1, c2')
    page.fill('#omit','u1')
    for w,h in [(800,600),(1280,800)]:
        page.set_viewport_size(dict(width=w,height=h))
        assert page.evaluate("document.querySelector('dialog [data-act=saveSetup]').getBoundingClientRect().bottom<=innerHeight && document.querySelector('#wizard').scrollWidth<=document.querySelector('#wizard').clientWidth+1")
    if len(sys.argv)>1:
        page.screenshot(path=str(Path(sys.argv[1]).with_name('selection.png')))
    page.click('dialog [data-act=welcome]')
    respond()
    respond()
    assert page.evaluate('R.welcome')
    assert page.locator('nav button').count()==7
    page.click('[data-act=commands]')
    assert page.locator('#commandItems button[data-act^=nav]').count()==7
    page.click('dialog [data-act=close]')
    page.click('[data-act=basic]')
    respond_basic=page.evaluate('window.command')
    plugin.window._handle(dict(event='message',data=respond_basic))
    assert page.locator('nav button').count()>7
    page.evaluate("run('setup')")
    page.select_option('#wMode','personal')
    page.select_option('#wColor','mint')
    page.click('[data-act=saveSetup]')
    assert page.evaluate('window.command.op')=='setup'
    respond()
    respond()
    assert page.evaluate("R.collectionMode.mode==='personal' && R.style.color==='mint' && !R.basic")
    page.evaluate("run('setup')")
    page.select_option('#wMode','full')
    page.select_option('#wColor','mono')
    page.click('[data-act=saveSetup]')
    respond()
    respond()
    assert page.evaluate("R.collectionMode.mode==='full'")
    page.click('[data-act=inbox]')
    page.click('[data-act=noticeMute]')
    respond()
    respond()
    assert page.evaluate('R.inbox.muted')
    page.click('[data-act=full]')
    page.select_option('#speedMode','custom-4')
    assert page.input_value('#speedMode')=='custom-4'
    page.select_option('#speedMode','fast')
    page.click('[data-act=beginFull]')
    assert page.evaluate('window.command.mode')=='fast'
    progress=dict(a=7,stage='history',total=299,complete=264,scanned=750,added=643,saved=350000,
                  interval=.7,mode='fast',rate=98,mb=65.7,known=299,estimate=890000,eta=2760,hour=750,counts=[['<img src=x>',81]])
    page.evaluate('s=>window.handler({sync:s})',progress)
    assert '46' in page.inner_text('#syncMetrics')
    example=dict(progress,complete=68,total=70,saved=158912,scanned=132338,added=100000,
                 remaining=300000,estimate=432338,percent=30.6,skipped=32318,pending=20,hour=132338,rate=128.2,eta=2340)
    for locale in ('en','ru'):
        page.evaluate('([lang,state])=>{cfg.lang=lang;syncState=state;syncInfo()}',[locale,example])
        assert page.inner_text('#scanPercent')==('30,6%' if locale=='ru' else '30.6%')
        assert '68 / 70' in page.inner_text('#syncMetrics')
        if len(sys.argv)>1:
            page.locator('dialog').screenshot(path=str(Path(sys.argv[1]).with_name('import-'+locale+'.png')))
        page.evaluate('()=>{syncState.percent=null;syncState.remaining=null;syncState.estimate=null;syncState.eta=null;paintSync()}')
        assert '%' not in page.inner_text('#scanPercent')
        assert page.locator('#syncMetrics .importTrack').count()==0
    page.evaluate('s=>{syncState=s;paintSync()}',progress)
    page.click('#countList summary')
    assert page.locator('#countList img').count()==0 and '81' in page.inner_text('#countList')
    page.click('#countList summary')
    page.select_option('#speedMode','auto')
    assert page.evaluate('window.command.mode')=='auto'
    page.click('#syncActions [data-act=pauseSync]')
    assert page.evaluate('window.command.paused')
    page.evaluate('s=>window.handler({sync:s})',dict(progress,paused=True))
    page.click('#syncActions [data-act=pauseSync]')
    assert not page.evaluate('window.command.paused')
    page.click('#syncActions [data-act=close]')
    page.click('[data-act=syncInfo]')
    page.click('[data-act=stopSync]')
    assert page.evaluate('window.command.op')=='cancel'
    page.evaluate('s=>window.handler({sync:s})',dict(progress,stage='stopped'))
    respond()
    page.click('#syncActions [data-act=close]')
    for i in range(600):
        v=dict(id=i+1,dialog_id=i%71+10,out=i%3==0,text='example',date=int(time.time())-i*3900,
               media=dict(type='voice',duration_ms=4500) if i%7==0 else {})
        plugin.on_update_hook('updateNewMessage',0,v)
    time.sleep(1.2)
    page.click('[data-act=refresh]')
    respond()
    sample=tl.TL_user(id=10,photo=tl.TL_userProfilePhoto(photo_id=99,dc_id=2))
    jpg=page.evaluate("()=>{let el=document.createElement('canvas');el.width=el.height=160;return el.toDataURL('image/jpeg').split(',')[1]}")
    page.evaluate("d=>window.handler(d)",dict(photoOwner=7,first=True,last=True,photos={'u'+str(i):jpg for i in range(10,81)}))
    for i in (i for i in range(22) if i != 2):
        page.click(f'[data-act=nav{i}]')
        respond()
        assert page.locator('section img:not(.portrait img)').count()==0
        assert page.locator('article, canvas').count()>0
        print(i,page.locator('h1').inner_text())
        if i==10:
            group=page.locator('.tracklist details[data-month]').first
            assert group.locator('.item[data-id]').count()==0
            group.locator('summary').click()
            page.wait_for_function("document.querySelector('.tracklist details[open]')?.dataset.filled==='1'")
            assert group.locator('.item[data-id]').count()==page.evaluate("extra().ranks[document.querySelector('.tracklist details[open]').dataset.month]?.length||0")
            group.locator('summary').click()
        if i==0 and len(sys.argv)>1: page.screenshot(path=sys.argv[1])
        if i in (0,3):
            page.wait_for_function("document.querySelector('.portrait img')?.naturalWidth===160")
        if i==0:
            assert page.locator('#releaseNotes p').count()==5
            page.click('[data-act=releaseSeen]')
            respond()
            respond()
            assert not page.locator('#releaseNotes').count()
            def side_save(action):
                page.click('[data-act='+action+']')
                respond()
                respond()
            page.click('[data-act=sideEdit]')
            assert not page.locator('[data-group=sidePin][value="2"]').count()
            page.check('[data-group=sidePin][value="3"]')
            page.uncheck('[data-group=sideShow][value="4"]')
            page.click('[data-act=sideUp1]')
            side_save('sideSave')
            assert page.evaluate('R.navigation.order.slice(0,3).join()')=='0,1,20'
            assert page.locator('nav button').first.get_attribute('data-act')=='nav3'
            assert not page.locator('nav [data-act=nav4]').count()
            side_save('sideFold0')
            assert not page.locator('nav [data-act=nav0]').count()
            assert page.locator('nav [data-act=nav3]').count()==1
            page.click('[data-act=sideEdit]')
            page.click('[data-act=sideReset]')
            side_save('sideSave')
            assert page.locator('nav [data-act^=nav]').count()==21
            assert page.evaluate('R.navigation.order.slice(0,3).join()')=='0,20,1'
            previous=page.input_value('#period')
            page.select_option('#period','30' if previous!='30' else '90')
            respond()
            page.click('[data-act=trailBack]')
            respond()
            assert page.input_value('#period')==previous
            page.click('[data-act=editBoard]')
            page.uncheck('[data-group=tiles][value="13"]')
            page.click('[data-act=saveBoard]')
            respond()
            respond()
            assert page.evaluate('R.layout.hidden.includes(13)')
            page.keyboard.press('Control+k')
            page.fill('#commandQuery','Стиль общения')
            assert page.locator('#commandItems button').count()==1
            page.keyboard.press('Escape')
        if i==21:
            page.select_option('#period','all')
            respond()
            page.click('[data-act=eraEditor]')
            page.fill('.eraName','Sample era')
            page.click('[data-act=eraSave]')
            respond()
            respond()
            assert 'Sample era' in page.inner_text('.eraStrip')
        if i==19:
            page.click('[data-act=compareApply]')
            respond()
            assert page.evaluate('R.comparison.data.total===0')
        if i==20:
            assert page.evaluate('R.journal.pulse[2][0]+R.journal.pulse[2][1]===D.total')
        if i==18:
            page.click('[data-act=setRules]')
            page.fill('#rulegap','20')
            page.click('[data-act=applyRules]')
            respond()
            respond()
            assert page.evaluate('R.policy.gap===20')
        if i in (16,17):
            kind='notes' if i==16 else 'goals'
            if i==17: page.click('[data-act=goalSubpagemine]')
            page.click('[data-act=add'+kind+']')
            page.fill('#entryTitle','<img> Test')
            page.click('[data-act=saveEntry]')
            respond()
            respond()
            assert '<img> Test' in page.inner_text('section')
            if len(sys.argv)>1:page.screenshot(path=str(Path(sys.argv[1]).with_name(kind+'.png')))
        if i==15:
            page.click('[data-act=verifyDb]')
            respond()
            assert page.evaluate('R.health.checked && R.health.consistent')
            if len(sys.argv)>1:page.screenshot(path=str(Path(sys.argv[1]).with_name('diagnostics.png')))
        if i==1:
            page.select_option('#scope','group')
            respond()
            assert page.locator('.empty').count()
            page.select_option('#scope','')
            respond()
        if i==1:
            assert page.evaluate('!!R.details')
            assert page.evaluate('''() => {
                const box=document.createElement('div');
                box.innerHTML=historyPanel([{date:'2021-03-31',score:40,values:[0.3],days:20},
                                            {date:'2021-04-30',score:55,values:[0.7],days:30}]);
                return box.querySelectorAll('[data-tip]').length===2 && box.textContent.includes('+15');
            }''')
        if i==3:
            page.evaluate("run('nav2')")
            respond()
            assert page.evaluate("page===3 && filter==='person'")
            page.fill('#find','Contact')
            scroll=page.evaluate("()=>{const el=document.querySelector('.table');el.scrollTop=180;return el.scrollTop}")
            assert scroll>0
            page.click('[data-act=nav1]')
            respond()
            page.click('[data-act=trailBack]')
            respond()
            assert page.input_value('#find')=='Contact'
            assert page.evaluate("document.querySelector('.table').scrollTop")==scroll
            page.click('[data-act=trailNext]')
            respond()
            assert page.evaluate('page===1')
            page.click('[data-act=trailBack]')
            respond()
            page.evaluate("document.querySelector('#find').value='';document.querySelector('#find').dispatchEvent(new Event('input',{bubbles:true}))")
            page.click('details:has([data-act=createGroup]) summary')
            page.click('[data-act=createGroup]')
            page.fill('#groupTitle','Sample')
            page.locator('[data-group=groupContact]').first.check()
            page.click('[data-act=saveGroup]')
            respond()
            respond()
            page.select_option('#localGroup',index=1)
            respond()
            assert page.evaluate('D.rows.length===1')
            page.select_option('#localGroup',index=0)
            respond()
            page.locator('[data-pin]').first.click()
            respond()
            assert page.locator('.favorites button').count()==1
            page.click('tr[data-id]')
            respond()
            page.locator('.heat').wait_for()
            page.click('[data-act=metadataAsk]')
            assert page.input_value('#metaLimit')=='100'
            page.click('[data-act=metadataStart]')
            assert page.evaluate('window.command.op==="metadata" && window.command.confirm && window.command.limit===100')
            page.evaluate("window.handler({done:true,metadata:[0,0,false]})")
            respond()
        if i==7:
            assert page.locator('canvas').count()==0
            page.click('[data-act=generateReport]')
            old_seq=page.evaluate('window.command.seq')
            page.click('[data-act=stopReport]')
            respond()
            page.evaluate("old=>window.handler({seq:old,error:'TimeoutError'})",old_seq)
            assert page.locator('canvas').count()==0
            assert page.locator('[data-act=generateReport]').is_visible()
            page.click('[data-act=generateReport]')
            respond()
            page.click('[data-act=next]')
            page.click('[data-act=png]')
            respond()
            assert list(Path(tmp).rglob('*.png'))
            page.select_option('#cardSize','9:16')
            page.click('[data-act=pdf]')
            respond()
            pdf=next(Path(tmp).rglob('*.pdf'))
            assert b'/MediaBox [0 0 1080 1920]' in pdf.read_bytes()
            page.click('[data-act=card-period]')
            respond()
            page.select_option('#period','30')
            respond()
            page.click('[data-act=generateReport]')
            respond()
            assert page.evaluate('D.days')==30
            page.click('[data-act=makeReport]')
            page.fill('#presetName','Sample')
            page.click('[data-act=moveUp_top]')
            page.select_option('#composeRatio','16:9')
            page.select_option('#composeTone','paper')
            page.click('[data-act=savePreset]')
            respond()
            respond()
            assert page.evaluate('R.templates[0].blocks.join()')=='top,overview'
            page.click('[data-act=makeReport]')
            page.select_option('#composeSaved','0')
            page.uncheck('#composeAll')
            page.locator('[data-group=composePeer]').first.check()
            page.click('#peerLater')
            page.locator('[data-group=composePeer]').first.check()
            assert page.evaluate('builderRows().length')==2
            page.locator('[data-group=composePeer]').first.uncheck()
            page.click('#peerEarlier')
            assert page.locator('[data-group=composePeer]').first.is_checked()
            assert page.evaluate('builderRows().length')==1
            assert page.locator('#composePreview canvas').count()==2
            assert page.evaluate("document.querySelector('#composePreview canvas').width")==1920
            page.click('[data-act=sendComposition]')
            assert page.evaluate('window.command.image.pages.length')==2
            respond()
            composed=next(f for f in Path(tmp).rglob('*.pdf') if f!=pdf)
            assert composed.read_bytes().count(b'/Type /Page ')==2
            assert b'/MediaBox [0 0 1920 1080]' in composed.read_bytes()
            if len(sys.argv)>1:Path(sys.argv[1]).with_name('builder.pdf').write_bytes(composed.read_bytes())
            page.click('[data-act=makeReport]')
            page.select_option('#composeFormat','png')
            page.select_option('#composeRatio','4:5')
            page.click('[data-act=sendComposition]')
            assert page.evaluate('window.command.op')=='png'
            import base64,struct
            image_bytes=base64.b64decode(page.evaluate('window.command.image'))
            assert struct.unpack('>II',image_bytes[16:24])==(1080,1350)
            respond()
            assert len(list(Path(tmp).rglob('*.png')))==2
            assert any(f.read_bytes()==image_bytes for f in Path(tmp).rglob('*.png'))
            page.click('[data-act=buildPdf]')
            page.locator('[data-group=reportPage]').first.uncheck()
            expected=page.locator('[data-group=reportPage]:checked').count()
            page.click('[data-act=sendPdf]')
            respond()
            multi=next(f for f in Path(tmp).rglob('*.pdf') if f not in (pdf,composed))
            assert expected>1 and multi.read_bytes().count(b'/Type /Page ')==expected
            if len(sys.argv)>1:Path(sys.argv[1]).with_name('multi.pdf').write_bytes(multi.read_bytes())
            page.select_option('#period','all')
            respond()
            page.click('[data-act=card-annual]')
            respond()
            page.click('[data-act=generateReport]')
            respond()
            if len(sys.argv)>1:Path(sys.argv[1]).with_suffix('.pdf').write_bytes(pdf.read_bytes())
        if i==8:
            page.click('[data-act=prefsGroup10]')
            page.click('[data-act=releaseOpen]')
            assert page.locator('dialog #releaseNotes p').count()==5
            page.keyboard.press('Escape')
            page.click('[data-act=prefsGroup1]')
            page.click('[data-act=tint-mint]')
            respond()
            page.click('[data-act=prefsGroup3]')
            page.check('[data-group=snow]')
            respond()
            assert page.locator('#flakes i').count()==34
            page.click('[data-act=prefsGroup0]')
            page.select_option('#lang','en')
            page.click('[data-act=save]')
            respond()
            respond()
            assert page.locator('h1').inner_text()=='Settings'
        if i==9:
            for tab in ('first','night','quiet','returns','voice','sessions','compare'):
                page.click('[data-act=social-'+tab+']')
                assert not errors,errors
            assert page.locator('.compareCards article').count()==3
            page.select_option('#addPeer',index=1)
            assert page.locator('.compareCards article').count()==4
        if i==10:
            page.locator('summary').first.click()
        if i==11:
            assert page.locator('.racer').count()
            page.select_option('#raceUnit','week')
            page.click('[data-act=racePlay]')
            page.click('[data-act=raceLast]')
            assert page.locator('#monthLabel').inner_text()
        if i==12:
            assert page.locator('#orbit g[data-id]').count()>1
            page.fill('#orbitFind','No match')
            page.locator('#orbitFind').press('Tab')
            assert page.locator('#orbit g[data-id]:not([style*=".22"])').count()==0
            page.fill('#orbitFind','')
        if i==13:
            page.locator('.goal .jump').first.click()
            cmd=page.evaluate('window.command')
            assert cmd['mid']>0 and cmd['op']=='open'
            page.evaluate("d=>window.handler(d)",dict(preview=cmd['token'],code=cmd['c'],mid=cmd['mid'],items=[[cmd['mid'],int(time.time()),True,'text','<b>test</b>']]))
            assert page.locator('.target').count()==1 and not page.locator('.target b').count()
            page.locator('dialog [data-act=close]').first.click()
        if i==14:
            page.click('[data-act=yearAgo]')
            respond()
            page.click('[data-act=todayRewind]')
            respond()
            assert page.locator('.memories').count()==1
            page.fill('#pastDate','2014-04-04')
            page.click('[data-act=rewindGo]')
            respond()
            assert page.locator('.empty').count()
        if i==7:
            page.check('#maskNames')
            assert page.evaluate('privateReport')
            for mode in ('friend','pass'):
                page.click('[data-act=card-'+mode+']')
                respond()
                if mode=='friend':
                    page.select_option('#friend',index=1)
                page.click('[data-act=generateReport]')
                respond()
                if mode=='friend':
                    page.click('[data-act=next]')
                page.click('[data-act=png]')
                respond()
            assert len(list(Path(tmp).rglob('*.png')))==4
        if i in (9,10,11,12,13,7,15,16,17,18,19,20) and len(sys.argv)>1:
            page.wait_for_timeout(350)
            page.screenshot(path=str(Path(sys.argv[1]).with_name('ext'+str(i)+'.png')))
    page.click('[data-act=privacy]')
    respond()
    assert page.evaluate('!trail.past.length&&!trail.future.length')
    assert not page.locator('.portrait').count()
    assert 'Contact 1' not in page.inner_text('body')
    page.click('[data-act=export]')
    page.click('[data-act=json]')
    respond()
    doc=json.loads(next(Path(tmp).rglob('Gram-*.json')).read_text(encoding='utf-8'))
    assert doc['rows'] and all('c' not in row and row['name'].startswith('Chat ') for row in doc['rows'])
    page.click('[data-act=privacy]')
    respond()
    if len(sys.argv)>1:
        for index in (0,15,16,17,18,19,20,21):
            page.click(f'[data-act=nav{index}]')
            respond()
            page.evaluate("""()=>{cfg.lang='ru';skin.snow=false;
                for(let r of D.rows)if(r.name.includes('<img'))r.name='Контакт 10';
                for(let x of [...(R.journal.notes||[]),...(R.journal.goals||[])])x.title=page===16?'Встреча команды':'Активность за месяц';
                if(R.eras?.length)R.eras[0].title='Первые встречи';
                render()}""")
            page.wait_for_timeout(450)
            page.screenshot(path=str(Path(sys.argv[1]).with_name('ru'+str(index)+'.png')))
    # Render the full navigation in each locale on synthetic fixtures.
    for language in ('ru','en'):
        page.click('[data-act=nav8]')
        respond()
        old_language=page.evaluate('cfg.lang')
        page.click('[data-act=prefsGroup0]')
        page.select_option('#lang',language)
        page.click('[data-act=save]')
        respond()
        respond()
        assert page.evaluate('cfg.lang')==language
        if language!=old_language:
            assert page.locator('#toast').is_hidden() and not page.locator('#toast').text_content()
        for index in (i for i in range(22) if i != 2):
            page.click(f'[data-act=nav{index}]')
            respond()
            assert page.evaluate('cfg.lang')==language
            assert page.locator('h1').first.inner_text().strip()
            if len(sys.argv)>1:
                page.screenshot(animations='disabled',path=str(Path(sys.argv[1]).with_name(f'qa-{language}{index}.png')))
            assert page.evaluate("!/(NaN|Infinity|undefined)/.test(document.querySelector('section').innerText)")
            if len(sys.argv)>1:
                page.set_viewport_size(dict(width=900,height=680))
                page.evaluate("window.oldTheme=cfg.theme;cfg.theme='light';render()")
                assert page.evaluate("document.body.scrollWidth<=innerWidth")
                page.screenshot(animations='disabled',path=str(Path(sys.argv[1]).with_name(f'light-{language}{index}.png')))
                page.set_viewport_size(dict(width=1280,height=800))
                page.evaluate("cfg.theme=window.oldTheme;render()")
            if index==0:
                print('Render ms',language,page.evaluate('''() => {
                    let t=performance.now();
                    for(let j=0;j<10;j++){render();void document.body.offsetHeight}
                    return (performance.now()-t)/10
                }'''))
            assert page.evaluate('document.body.scrollWidth<=innerWidth')
            assert page.evaluate("!document.querySelector('section').innerText.includes('NaN')")
            if index==0:
                assert page.evaluate("pluralChat(21)") == ('чат' if language=='ru' else 'chats')
                assert page.evaluate("pluralChat(12)") == ('чатов' if language=='ru' else 'chats')
                assert page.evaluate("errorText('FLOOD_WAIT_42').includes('42')")
        if len(sys.argv)>1:
            page.click('[data-act=privacy]')
            respond()
            for index in (0,4,16):
                page.click(f'[data-act=nav{index}]')
                respond()
                page.evaluate('''()=>{skin.snow=false;render();document.querySelector('nav').scrollTop=0}''')
                assert page.evaluate('cfg.lang')==language
                assert not page.locator('.portrait').count()
                assert 'Contact 1' not in page.inner_text('body')
                page.screenshot(animations='disabled',path=str(Path(sys.argv[1]).with_name('public-'+language+str(index)+'.png')))
            page.click('[data-act=privacy]')
            respond()
    print('Both locales: 21 pages each')
    page.fill('#navFind','Settings')
    assert page.locator('nav button[data-act^=nav]').count()==1
    page.press('#navFind','Enter')
    respond()
    page.fill('#preferences','Motion')
    assert page.locator('section .grid>article:visible').count()==1
    page.fill('#preferences','')
    page.click('[data-act=prefsGroup1]')
    page.select_option('#theme','graphite')
    respond()
    page.select_option('#density','dense')
    respond()
    page.click('[data-act=prefsGroup3]')
    page.select_option('#motion','off')
    respond()
    page.click('[data-act=nav0]')
    respond()
    assert page.evaluate("cfg.theme==='graphite' && skin.motion==='off' && skin.size==='dense'")
    assert page.evaluate("document.getAnimations().length===0")
    plot=page.locator('.field').first.bounding_box()
    x,y=plot['x'],plot['y']+15
    page.mouse.move(x+8,y)
    page.mouse.down()
    page.mouse.move(x+plot['width']/2,y,steps=4)
    page.mouse.up()
    assert page.locator('[data-plot=reset]').first.is_enabled()
    page.locator('[data-plot=reset]').first.click()
    page.locator('[data-plot=full]').first.click()
    assert page.locator('#chartHost .field').is_visible()
    page.keyboard.press('Escape')
    page.wait_for_selector('#chartHost .field',state='detached')
    page.locator('[data-line="1"]').first.click()
    assert page.locator('[data-line="1"]').first.get_attribute('aria-pressed')=='false'
    page.evaluate("run('nav3');run('nav4');window.handler({seq:seq-1,error:'late'})")
    respond()
    assert page.evaluate('page===4 && !pendingView && D.total>0')
    page.click('.brand')
    respond()
    assert page.evaluate('document.documentElement.hasAttribute("data-compact")')
    page.click('.brand')
    respond()
    page.set_viewport_size(dict(width=560,height=760))
    page.click('[data-act=nav0]')
    respond()
    assert page.evaluate('document.body.scrollWidth')<=560
    assert not errors,errors
    browser.close()
    plugin.on_plugin_unload()
    assert not plugin.worker.is_alive() and not plugin.reader_thread.is_alive()
    print('OK')




# Paginated imports, interrupted page and server backoff with synthetic responses only.
from datetime import date
from threading import Event
with tempfile.TemporaryDirectory() as tmp:
    pl=module['GramAnalytics']()
    pl.st=module['Store'](str(Path(tmp)/'test.db'))
    pl.live=queue.Queue()
    pl.cancel=Event()
    pl.quit=Event()
    replies=[]
    pl.post=lambda **kw:replies.append(kw)
    today=date.today()
    calls=[]
    def mock_page(a,c,offset,end):
        calls.append(offset)
        return types.SimpleNamespace(messages=[m] if not offset else []),'',(c,'person','X')
    pl.page_request=mock_page
    pl.history(7,today,today,['u2'])
    assert calls==[0,10] and replies[-1]['added']==1
    pl.page_request=lambda *args:(None,'FLOOD_WAIT_3',None)
    pl.history(7,today,today,['u2'])
    assert pl.st.get('wait')>time.time()+3
    assert replies[-1]['error']=='FLOOD_WAIT_3'
    pl.st.db.close()
    print('Pagination and FLOOD_WAIT OK')

# Two pages of main dialogs, an archive, two history rounds, then a checkpointed rerun.
with tempfile.TemporaryDirectory() as tmp:
    pl=module['GramAnalytics']()
    pl.st=module['Store'](str(Path(tmp)/'test.db'))
    pl.local_dialogs=[]
    pl.window=None
    pl.post=lambda **kw:None
    calls=[]
    def mock(req):
        calls.append(req)
        tl_runtime.serialize(req)
        if type(req).__name__=='TL_messages_getDialogs':
            uid=3 if req.folder_id else 2
            if req.offset_id:
                return tl.TL_messages_dialogs(dialogs=[],messages=[],users=[],chats=[])
            user=tl.TL_user(id=uid,access_hash=3,first_name='Test',photo=sample.photo)
            peer=tl.TL_peerUser(user_id=uid)
            return tl.TL_messages_dialogsSlice(count=1,dialogs=[tl.TL_dialog(peer=peer,top_message=20)],users=[user],
                 chats=[],messages=[tl.TL_message(id=20,peer_id=peer,date=int(time.time()))])
        return tl.TL_messages_messagesSlice(count=2,messages=[tl.TL_message(id=20,date=int(time.time()),message='X')] if not req.offset_id else [])
    for repeat in range(2):
        job=module['FullImport'](pl,7)
        job.request=mock
        job.run()
        assert job.status['complete']==2
        assert job.status['added']==(0 if repeat else 2)
    assert pl.photos==(7,{}) and set(pl.portraits)=={'u2','u3'}
    assert len(calls)==12
    before=list(pl.st.db.execute("SELECT * FROM kv WHERE k LIKE 'full:%'"))
    refresh=module['AvatarRefresh'](pl,7)
    refresh.request=mock
    refresh.run()
    assert before and before==list(pl.st.db.execute("SELECT * FROM kv WHERE k LIKE 'full:%'"))
    assert len(calls)==16 and all(type(r).__name__=='TL_messages_getDialogs' for r in calls[12:])
    assert [r.peer.user_id for r in calls[4:8]]==[2,3,2,3]
    pl.st.db.close()
    print('All dialogs, archive, round robin and resume OK')

# Simulate a delayed client callback, including a 21-minute network pause.
from unittest.mock import patch,Mock
from queue import Empty
with tempfile.TemporaryDirectory() as tmp:
    pl=module['GramAnalytics']()
    pl.st=module['Store'](str(Path(tmp)/'test.db'))
    notes=[]
    pl.post=lambda **kw:notes.append(kw['sync'])
    job=module['FullImport'](pl,7)
    job.service=lambda:None
    q=Mock()
    q.get.side_effect=[Empty(),Empty(),('late answer','')]
    with patch('time.monotonic',side_effect=[0,301,1265]):
        assert job.wait_for_reply(q)==('late answer','')
    assert [n['elapsed'] for n in notes]==[301,1265,0]
    q.get.side_effect=[Empty()]
    with patch('time.monotonic',side_effect=[0,3601]):
        assert job.wait_for_reply(q)==(None,'TIMEOUT')
    job.service=Mock(side_effect=InterruptedError)
    try:
        job.wait_for_reply(q)
        raise AssertionError('cancel ignored')
    except InterruptedError:
        pass
    pl.st.db.close()
    print('Delayed reply, timeout and cancellation OK')

# Resume an actual v1.2.1 key, interrupt partway through a batch, and reopen SQLite.
with tempfile.TemporaryDirectory() as tmp:
    path=str(Path(tmp)/'analytics.db')
    pl=module['GramAnalytics']()
    pl.st=module['Store'](path)
    pl.local_dialogs=[]
    pl.window=None
    pl.post=lambda **kw:None
    with pl.st.db:
        pl.st.put('full:7:u2',[0,3500,4000])
        pl.st.put('full:7:u3',[20,0,0])
    pl.handle(dict(op='settings',a=7,cfg={'lang':'en'}),None)
    def makejob():
        job=module['FullImport'](pl,7)
        job.list_folder=lambda folder:None
        job.dialogs={'u2':(('u2','person','X'),tl.TL_inputPeerUser(user_id=2,access_hash=3),4000),
                     'u3':(('u3','person','Y'),tl.TL_inputPeerUser(user_id=3,access_hash=4),20)}
        return job
    job=makejob()
    seen=[]
    def pages(req):
        assert req.peer.user_id==2 and req.offset_id==3500-100*len(seen)
        if len(seen)==13:raise InterruptedError()
        seen.append(req.offset_id)
        return tl.TL_messages_messagesSlice(count=4000,offset_id_offset=4000-req.offset_id,
                messages=[tl.TL_message(id=i,date=int(time.time()),message='X') for i in range(req.offset_id-1,req.offset_id-101,-1)])
    job.request=pages
    with patch.object(pl.st,'add',wraps=pl.st.add) as add:
        try: job.run()
        except InterruptedError: pass
        assert add.call_count==2,add.call_count
    assert job.status['added']==1300
    pl.st.db.close()
    pl.st=module['Store'](path)
    assert pl.st.get('full:7:u2')==[0,2200,4000]
    job=makejob()
    def finish(req):
        assert req.offset_id==2200 and req.peer.user_id==2
        return tl.TL_messages_messages(messages=[])
    job.request=finish
    job.run()
    assert pl.st.get('full:7:u2')==[4000,0,0]
    job=makejob()
    job.dialogs['u2']=(*job.dialogs['u2'][:2],4001)
    def delta(req):
        assert req.min_id==4000 and req.offset_id==0
        return tl.TL_messages_messages(messages=[tl.TL_message(id=4001,date=int(time.time()),message='new')])
    job.request=delta
    job.run()
    assert job.status['added']==1 and pl.st.get('full:7:u2')==[4001,0,0]
    job=makejob()
    job.set_mode('auto')
    for _ in range(60):job.tune(.1)
    assert job.delay==.5
    job.tune(.1,True)
    assert job.delay>=1.5
    pl.quit=Event()
    pl.cancel=Event()
    pl.tasks=queue.Queue()
    pl.live=queue.Queue()
    job.controls.put(('fast',True))
    job.controls.put((None,False))
    job.service()
    assert not job.paused and job.delay==.7
    g=job.request.__globals__
    outcomes=iter(['FLOOD_WAIT_3','NETWORK_ERROR',''])
    def send(req,callback):
        reason=next(outcomes)
        callback('ok',types.SimpleNamespace(text=reason) if reason else None)
        return 1
    clock=[1000.]
    pl.cancel.wait=lambda t:clock.__setitem__(0,clock[0]+t)
    with patch.dict(g,send_request=send,run_on_ui_thread=lambda fn:fn(),get_user_config=lambda:types.SimpleNamespace(getClientUserId=lambda:7)),patch('time.time',side_effect=lambda:clock[0]):
        assert job.request(None)=='ok'
        assert clock[0]>=1010 and job.status['retries']==1
    pl.st.db.close()
    print('Legacy cursor, 1000+300 commits, resume, delta, pacing, pause and retry OK')

# Only accessible peer profile images on the current DC, never message media.
import base64
with tempfile.TemporaryDirectory() as tmp:
    pl=module['GramAnalytics']()
    pl.st=module['Store'](str(Path(tmp)/'test.db'))
    pl.window=True
    pl.quit=Event()
    pl.photo_after=0
    pl.photo_replies=queue.Queue()
    posts=[]
    pl.post=lambda **kw:posts.append(kw)
    peer=tl.TL_inputPeerUser(user_id=10,access_hash=3)
    pl.publish_photos(7,{'u10':(peer,99,2),'c9':(peer,98,4)})
    pl.visible=(7,('c9','u10'))
    def answer(req,cb):
        tl_runtime.serialize(req)
        if isinstance(req,tl.TL_help_getNearestDc):
            cb(tl.TL_nearestDc(this_dc=2,nearest_dc=4),None)
        else:
            assert req.location.photo_id==99 and not req.location.big
            cb(tl.TL_upload_file(bytes=base64.b64decode(jpg)),None)
        return 1
    with patch.dict(pl._pump_photo.__globals__,send_request=answer,run_on_ui_thread=lambda fn:fn(),get_user_config=lambda:types.SimpleNamespace(getClientUserId=lambda:7)):
        for _ in range(4):
            pl.photo_after=0
            pl._pump_photo()
        assert posts[-1]['photos']=={'u10':jpg},list(posts[-1].keys())
        assert pl.photos == (7, {'u10': (99, jpg)})
    pl.st.db.close()
    print('Profile photo routing and JPEG delivery OK')

# Deleted user without a username, read-only message focus, incorrect peer filtered.
pl=module['GramAnalytics']()
pl.window=True
pl.quit=Event()
pl.preview_at=0
pl.sync_status=None
pl.peers=(7,{'u10':tl.TL_inputPeerUser(user_id=10,access_hash=3)})
notes=[]
pl.post=lambda **kw:notes.append(kw)
def dialog_read(req,callback):
    tl_runtime.serialize(req)
    assert req.offset_id==42 and req.add_offset<0 and req.limit==21
    callback(tl.TL_messages_messages(messages=[tl.TL_message(id=42,peer_id=tl.TL_peerUser(user_id=i),date=int(time.time()),out=True,message='test') for i in [10,11]]),None)
    return 1
with patch.dict(pl.open_dialog.__globals__,send_request=dialog_read,active=lambda:7,peer_meta=lambda a,d:(('u10','person',''),None)):
    pl.open_dialog(dict(a=7,active=7,c='u10',mid=42,token=1))
    assert len(notes[-1]['items'])==1 and notes[-1]['items'][0][0]==42
    pl.open_dialog(dict(a=8,active=7,c='u10',mid=42,token=2))
    assert notes[-1]['error']=='account'
    print('Private viewer anchor and account checks OK')


# Exercise both SDK constructors without connecting to Telegram.
from types import SimpleNamespace as Obj
pl.cancel=Event()
pl.flush=lambda:None
for code,peer,kind in [('u10',tl.TL_inputPeerUser(user_id=10,access_hash=3),'TL_messages_getMessages'),
                       ('c10',tl.TL_inputPeerChannel(channel_id=10,access_hash=3),'TL_channels_getMessages')]:
    def get_batch(req,callback):
        assert type(req).__name__==kind and [m.id for m in req.id]==[9,7]
        assert tl_runtime.serialize(req)
        callback(tl.TL_messages_messages(messages=[]),None)
        return 1
    with patch.dict(pl.page_request.__globals__,send_request=get_batch,active=lambda:7,run_on_ui_thread=lambda f:f(),
                    get_messages_controller=lambda:Obj(getInputPeer=lambda d:peer),peer_meta=lambda a,d:((code,'group',''),None)):
        assert pl.page_request(7,code,0,0,[9,7])[1]==''
        assert pl.page_request(8,code,0,0,[9,7])[1]=='account'
pl.st=module['Store'](':memory:')
day=module['date'](2023,1,1)
pl.st.add([module['event'](7,'g1','group','Sample',i,module['stamp'](day),False,'text') for i in range(1,104)])
pl.page_request=lambda *args:(Obj(messages=[]),'',None)
pl.metadata_job(7,'g1',day,day,100)
assert notes[-1]['metadata']==[100,0,True]
pl.st.put('wait',0)
pl.page_request=lambda *args:(None,'FLOOD_WAIT_3',None)
pl.metadata_job(7,'g1',day,day,100)
assert notes[-1]['error']=='FLOOD_WAIT_3'
assert len(module['metadata_page'](pl.st,7,'g1',day,day,100)[2])==3
pl.cancel.set()
pl.st.put('wait',0)
pl.st.put('floodUntil',0)
try:
    pl.metadata_job(7,'g1',day,day,100)
except InterruptedError:
    pass
else:
    raise AssertionError('cancel')
pl.st.db.close()
print('Metadata requests, limits, cancellation and FLOOD_WAIT OK')

# Collection settings are locked while scanning. Menu preferences stay writable.
with tempfile.TemporaryDirectory() as tmp:
    pl=module['GramAnalytics']()
    pl.st=module['Store'](str(Path(tmp)/'mode.db'))
    pl.window=None
    from threading import Event
    pl.tasks=queue.Queue()
    pl.quit=Event()
    pl.cancel=Event()
    pl.syncing=True
    pl.flush=lambda:None
    errors=[]
    pl.post=lambda **kw:errors.append(kw.get('error'))
    job=module['FullImport'](pl,7)
    for op in ('basic','setup'):
        pl.tasks.put((dict(op=op,a=7,basic=True),None))
        job.service()
    saved=pl.st.get('basic:7') and not pl.st.get('collection:7')
    pl.st.db.close()
    assert errors==['busy'],errors
    assert saved
    print('Menu persistence and policy lock OK')

for mode in ('full','personal','select'):
    with tempfile.TemporaryDirectory() as tmp:
        pl=module['GramAnalytics']()
        pl.st=module['Store'](str(Path(tmp)/'progress.db'))
        pl.local_dialogs=[(('g2','group','Fixture'),None,1000)]
        pl.publish_photos=lambda *args:None
        pl.window=None
        states=[]
        pl.post=lambda **kw:states.append(kw['sync'])
        pl.st.put('collection:7',module['collection'](dict(mode=mode,cats=['group'])))
        def job():
            j=module['FullImport'](pl,7)
            j.list_folder=lambda folder:None
            return j
        j=job()
        key=module['position_key'](7,'g2','group',j.policy)
        pl.st.put(key,[0,601,1000])
        def request(req):
            if req.offset_id==601:
                return tl.TL_messages_messagesSlice(count=1000,offset_id_offset=400,
                    messages=[tl.TL_message(id=i,date=int(time.time()),out=i%2==0,message='x') for i in range(600,500,-1)])
            assert req.offset_id==501
            raise InterruptedError()
        j.request=request
        try:
            j.run()
            raise AssertionError('stop ignored')
        except InterruptedError:
            j.show(stage='stopped')
        assert states[-1]['remaining']==500 and states[-1]['percent']==16.6
        assert states[-1]['added']==(50 if mode=='personal' else 100)
        assert states[-1]['skipped']==100-states[-1]['added']
        assert pl.st.get(key)==[0,501,1000]
        j=job()
        def finish(req):
            assert req.offset_id==501
            return tl.TL_messages_messages(messages=[])
        j.request=finish
        j.run()
        assert states[-1]['remaining']==0 and states[-1]['added']==0
        j=job()
        j.request=lambda req:1/0
        j.run()
        assert states[-1]['scanned']==0 and states[-1]['percent'] is None
        pl.st.db.close()
print('Three collection modes: progress, resume and restart OK')
