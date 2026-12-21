from core import *
from achievements import achievement_update
from analysis_ext import sha256, ViewCache, view_snapshot, conversation_start
from sync import FullImport, AvatarRefresh, directory_entry
from imports import *
from threading import Thread, Event
from queue import Queue, Empty, Full
from base_plugin import BasePlugin, MenuItemType, MenuItemData
from ui.webapp import WebApp
from org.telegram.messenger.browser import Browser
from ui.settings import Text
from file_utils import get_plugin_dir, pick_file
from android_utils import run_on_ui_thread
from client_utils import get_user_config, get_messages_controller, send_request
from org.telegram.tgnet import TLRPC


def active():
    return int(get_user_config().getClientUserId() or 0)


def peer_meta(a,d,hint=''):
    ctrl=get_messages_controller()
    peer=ctrl.getUser(d) if d>0 else ctrl.getChat(-d)
    if d>0:
        name=' '.join(filter(None,[getattr(peer,'first_name',''),getattr(peer,'last_name','')]))
        cat='saved' if d==a else 'bot' if getattr(peer,'bot',False) else 'person'
        prefix='u'
    else:
        name=getattr(peer,'title','')
        channel=hint=='channel' or (not hint and type(peer).__name__=='TL_channel')
        cat='channel' if channel and not getattr(peer,'megagroup',False) else 'group'
        prefix='c' if channel else 'g'
    return (prefix+str(abs(d)),cat,label(name)),getattr(peer,'username',None)


def dialog(code):
    return int(code[1:])*(1 if code.startswith('u') else -1)


class GramAnalytics(BasePlugin):
    text_accounts=()

    def on_plugin_load(self):
        self.folder=get_plugin_dir(__id__)
        if not self.folder:
            raise RuntimeError("Gram Analytics: plugin data directory unavailable")
        self.tasks=Queue()
        self.next_backup=0
        self.views=Queue(maxsize=1)
        self.latest=None
        self.ready=Event()
        self.reader_thread=Thread(target=self.read_views,daemon=True,name='GramViews')
        self.live=Queue()
        self.import_job=None
        self.preview_at=0
        self.peers=(None,{})
        self.quit=Event()
        self.cancel=Event()
        self.window=None
        self.photos=(None,{})
        self.portraits={}
        self.visible=(None,())
        self.photo_replies=Queue()
        self.photo_requests={}
        self.photo_after=0
        self.photo_dc=None
        self.photo_retry={}
        self.photo_absent={}
        self.sync_status=None
        self.syncing=False
        self.failure=None
        self.text_accounts=()
        self.paused=False
        self.busy=False
        self.worker=Thread(target=self.loop,daemon=True,name='GramAnalytics')
        self.reader_thread.start()
        self.worker.start()
        self.add_menu_item(MenuItemData(MenuItemType.DRAWER_MENU,'Gram Analytics',self.show))

    def create_settings(self):
        return [Text('Gram Analytics',on_click=self.show)]

    def on_plugin_unload(self):
        self.quit.set()
        self.cancel.set()
        self.tasks.put(None)
        window,self.window=self.window,None
        self.latest=None
        if window:
            try:
                window.close()
            except Exception:
                self.failure='WebViewCloseError'
        self.enqueue_view(None)
        self.ready.set()
        self.worker.join(3)
        self.reader_thread.join(3)

    def show(self,*args):
        if self.quit.is_set(): return
        if self.window:
            self.window.close()
        self.latest=None
        app=WebApp('Gram Analytics',html=HTML,width=1280,height=800,on_message=lambda q: self.receive(q) if self.window is app else None)
        def closed():
            if self.window is app:
                self.latest=None
                self.window=None
                self.publish_photos(None,{})
                if not self.syncing:
                    self.cancel.set()
        app.on_close=closed
        self.window=app
        try:
            app.show()
        except RuntimeError:
            self.window=None
            app.close()
            from ui.bulletin import BulletinHelper
            BulletinHelper.show_error("Gram Analytics: WebView unavailable / WebView недоступен")
            return
        # lib_webview 0948a299 on Windows can leave the initial document blank.
        # Render the same bundled page in our own empty panel, without navigation.
        def mount():
            if self.window is app and self.latest is None and not self.quit.is_set():
                app.eval("if(location.href==='about:blank' && !document.querySelector('main')){"
                         "document.open();document.write("+json.dumps(HTML,ensure_ascii=False)+");document.close();}")
        run_on_ui_thread(mount,350)
        run_on_ui_thread(mount,3200)

    def post(self,**payload):
        win=self.window
        if win and not self.quit.is_set():
            def emit():
                if win is self.window and not self.quit.is_set():
                    win.send(payload)
            run_on_ui_thread(emit)

    def publish_photos(self,a,photos):
        # Replace versioned references after an import or explicit diagnostics request.
        self.portraits={}
        for k in photos:
            if len(self.portraits)>=256: break
            self.portraits[k]=photos[k]
        self.photos=(a,{})
        self.photo_dc=None
        self.photo_requests={}
        self.photo_retry={}
        self.photo_absent={}
        self.photo_after=0
        self.visible=(a,())
        self.send_photos(a)

    def send_photos(self,a):
        if a and self.window and self.photos[0]==a:
            self.post(photoOwner=a,photos={},first=True,last=True)

    def pump_photo(self):
        try:
            self._pump_photo()
        except Exception:
            self.photo_after=time.time()+5

    def _pump_photo(self):
        owner,cache=self.photos
        now=time.time()
        def bounded(mapping,k,v,limit):
            mapping.pop(k,None)
            mapping[k]=v
            while len(mapping)>limit:
                mapping.pop(next(iter(mapping)))
        def retry(key):
            count=self.photo_retry.get(key,(0,0))[0]+1
            bounded(self.photo_retry,key,(count,now+min(300,2**min(8,count))),256)
        while not self.photo_replies.empty():
            ticket,res,error=self.photo_replies.get_nowait()
            if self.photo_requests.pop(id(ticket),None) is not ticket: continue
            typ,ids,_,version=ticket
            if error=='obsolete': continue
            flood=re.search(r'FLOOD(?:_PREMIUM)?_WAIT_(\d+)',error)
            if flood:
                self.photo_after=now+int(flood[1])+3
                with self.st.db:
                    until=max(self.photo_after,self.st.get('floodUntil',0),self.st.get('wait',0))
                    self.st.put('floodUntil',until)
                    self.st.put('wait',until)
                return
            if error or res is None:
                for k in ids: retry(k)
                continue
            if typ=='meta':
                found=set()
                for obj in list(getattr(res,'users',[]) or [])+list(getattr(res,'chats',[]) or []):
                    entry=directory_entry(owner,obj)
                    if not entry: continue
                    meta,ip=entry
                    k=meta[0]
                    if k not in ids: continue
                    found.add(k)
                    pic=getattr(obj,'photo',None)
                    ver=getattr(pic,'photo_id',None)
                    dc=getattr(pic,'dc_id',None)
                    if ver and dc:
                        bounded(self.portraits,k,(ip,ver,dc),256)
                        self.photo_retry.pop(k,None)
                    else:
                        bounded(self.photo_absent,k,now+600,256)
                for k in ids:
                    if k not in found: retry(k)
            elif typ=='dc':
                self.photo_dc=getattr(res,'this_dc',None)
                if not self.photo_dc: retry(ids[0])
            else:
                code=ids[0]
                raw=getattr(res,'bytes',None)
                if isinstance(raw,(bytes,bytearray)) and 32<len(raw)<=65536 and raw[:2]==bytes((255,216)) and raw[-2:]==bytes((255,217)) and self.portraits.get(code,(0,None))[1]==version:
                    bounded(cache,code,(version,base64.b64encode(raw).decode('ascii')),96)
                    self.photo_retry.pop(code,None)
                else: retry(code)
        for key,ticket in list(self.photo_requests.items()):
            if now-ticket[2]>=12:
                for k in ticket[1]: retry(k)
                self.photo_requests.pop(key,None)
        if len(self.photo_requests)>=3 or any(t[0]!='image' for t in self.photo_requests.values()):return
        waiting={k for job in self.photo_requests.values() for k in job[1]}
        a,ids=self.visible
        if not self.window or a!=owner or not a or not ids: return
        hit={k:cache[k][1] for k in ids if k in cache and self.portraits.get(k,(0,None))[1]==cache[k][0]}
        if hit:
            self.post(photoOwner=a,photos=hit,last=True)
            if self.visible==(a,ids): self.visible=(a,tuple(k for k in ids if k not in hit))
        if now<max(self.photo_after,self.st.get('floodUntil',0),self.st.get('wait',0)): return
        pending=[k for k in ids if k not in waiting and k not in hit and self.photo_retry.get(k,(0,0))[1]<=now and self.photo_absent.get(k,0)<=now]
        if not pending:return
        code=next((k for k in pending if k in self.portraits and (not self.photo_dc or self.portraits[k][2]==self.photo_dc)),None)
        version=0
        if code:
            keys=(code,)
            if not self.photo_dc:
                typ='dc'; req=TLRPC.TL_help_getNearestDc()
            else:
                typ='image';peer,version,_=self.portraits[code]
                loc=TLRPC.TL_inputPeerPhotoFileLocation(peer=peer,photo_id=version,big=False)
                req=TLRPC.TL_upload_getFile(location=loc,offset=0,limit=65536)
        else:
            typ='meta';keys=tuple(k for k in pending if k not in self.portraits)[:8]
            if not keys:return
        ticket=(typ,keys,now,version)
        self.photo_requests[id(ticket)]=ticket
        self.photo_after=now+.09
        def ask():
            def done(res,err):
                self.photo_replies.put((ticket,res,str(getattr(err,'text','') or '')))
                if self.window and not self.quit.is_set() and hasattr(self,'tasks'): self.tasks.put(None)
            if self.quit.is_set() or not self.window or self.photo_requests.get(id(ticket)) is not ticket or active()!=a or self.visible[0]!=a:
                self.photo_replies.put((ticket,None,'obsolete'))
                return
            try:
                if typ=='meta':
                    ctrl=get_messages_controller()
                    peers=[]
                    for k in keys:
                        ip=ctrl.getInputPeer(dialog(k))
                        if type(ip).__name__!='TL_inputPeerEmpty': peers.append(TLRPC.TL_inputDialogPeer(peer=ip))
                    if not peers: done(None,None); return
                    request=TLRPC.TL_messages_getPeerDialogs(peers=peers)
                else: request=req
                if not send_request(request,done):done(None,None)
            except Exception:done(None,None)
        run_on_ui_thread(ask)

    def on_update_hook(self,update_name,account,update):
        if self.quit.is_set() or update_name not in ('updateNewMessage','updateNewChannelMessage','updateEditMessage','updateEditChannelMessage','updateDeleteChannelMessages','updateDeleteMessages'):
            return
        try:
            if update_name.startswith('updateDelete'):
                owner=active()
                # Skip unscoped Telegram deletions. IDs alone may collide across peers.
                if owner and update.get('owner_id')==owner and update.get('dialog_id'):
                    meta,_=peer_meta(owner,int(update['dialog_id']),update.get('peer_type'))
                    self.live.put(dict(owner=owner,code=meta[0],ids=update['messages']))
                return
            v=update.get('message',update)
            if not isinstance(v,dict) or v.get('service') or 'out' not in v or not v.get('dialog_id'):
                return
            a=active()
            if not a or v.get('owner_id',a)!=a:
                return
            meta,_=peer_meta(a,int(v['dialog_id']),v.get('peer_type'))
            media=v.get('media') or {}
            k=media.get('type','text')
            row=event(a,*meta,v['id'],v['date'],v['out'],'text' if k=='webpage' else k,
                      v.get('text'),media.get('size'),media.get('duration_ms'),v.get('reply_to'),v.get('fwd_date'),v.get('edit_date') or update_name.startswith('updateEdit'),a in self.text_accounts)
            if row:
                self.live.put(enrich(row,v))
        except Exception:
            self.failure='event'

    def enqueue_view(self,q):
        # Only the newest request can publish. Never wait for the reader on the UI thread.
        while True:
            try:
                self.views.put_nowait(q)
                return
            except Full:
                try:self.views.get_nowait()
                except Empty:pass

    def receive(self,q):
        if self.quit.is_set() or not isinstance(q,dict): return
        try:
            op=q['op']
            if q.get('private') and op in ('archive','restore','legacy','full','photos','dialogs','open','visiblePhotos','metadata'):
                self.post(error='privacy')
                return
            if op=='cancel':
                self.cancel.set()
                return
            if self.failure and not self.worker.is_alive():
                self.post(error=self.failure)
                return
            q['active']=active()
            q['a']=int(q.get('a') or q['active'])
            if op=='visiblePhotos':
                if q['a']==q['active'] and q['a']:
                    if self.photos[0]!=q['a']: self.publish_photos(q['a'],{})
                    self.visible=(q['a'],tuple(dict.fromkeys(k for k in q.get('codes',[])[:24] if isinstance(k,str) and re.fullmatch(r'[ugc][1-9][0-9]{0,14}',k))))
                    self.tasks.put(None)
                return
            if op=='control':
                job=self.import_job
                if job and job.a==q['a']==q['active']:
                    job.controls.put((q.get('mode'),q.get('paused')))
                return
            if op=='open':
                self.open_dialog(q)
                return
            if self.syncing and op not in ('basic','view','style','pin','png','pdf','entry','rules','model','dashboard','inbox','groupEdit','eras','navigation','template'):
                self.post(error='busy')
                return
            if op=='photos' and (not q['a'] or q['active']!=q['a']):
                self.post(error='account')
                return
            if op=='full':
                if not q['a'] or q['active']!=q['a']:
                    self.post(error='account')
                    return
                self.local_dialogs=[]
                ctrl=get_messages_controller()
                for d in ctrl.getAllDialogs():
                    if d.id:
                        meta,_=peer_meta(q['a'],int(d.id))
                        ip=ctrl.getInputPeer(int(d.id))
                        if type(ip).__name__!='TL_inputPeerEmpty':
                            self.local_dialogs.append((meta,ip,int(d.top_message)))
            if op=='dialogs':
                if q['a']!=q['active'] or not q['a']:
                    self.post(error='account')
                    return
                meta=[peer_meta(q['a'],int(d.id))[0] for d in get_messages_controller().getAllDialogs() if d.id]
                self.post(choices=meta,source='history',wizard=q.get('wizard') is True,a=q['a'])
                return
            if op in ('archive','restore','legacy'):
                ext='gram' if op=='restore' else 'json'
                source_window=self.window
                def picked(paths):
                    if self.quit.is_set() or self.window is not source_window:
                        return
                    if paths:
                        self.tasks.put((q,paths[0]))
                    else:
                        self.post(done=True)
                pick_file(picked,title='Gram Analytics',filters='Data (*.'+ext+')')
                return
            if op=='stopView':
                if self.latest and self.latest.get('seq')==q.get('seq') and self.latest.get('a')==q['a']:
                    self.latest=None
                return
            if op=='view':
                q['enqueuedAt']=time.monotonic()
                if q.get('private') or q['a']!=q['active'] or self.photos[0] not in (None,q['a']):
                    self.publish_photos(None,{})
                self.latest=q
                self.enqueue_view(q)
                return
            self.tasks.put((q,None))
        except Exception:
            self.post(error='request')

    def open_dialog(self,q):
        a,code=q['a'],q['c']
        if not a or a!=q['active'] or not re.fullmatch('[ugc][1-9][0-9]{0,14}',code):
            self.post(error='account')
            return
        mid=int(q.get('mid') or 0)
        if not 0<=mid<=MAX_ID:
            raise ValueError('message')
        d=dialog(code)
        meta,name=peer_meta(a,d)
        if not q.get('preview'):
            if code.startswith('c') and mid:
                self.post(nativeOpen=q.get('token'))
                Browser.openInExternalApp(None,'tg://privatepost?channel='+code[1:]+'&post='+str(mid))
                return
            if not mid and name and meta[0]==code and re.fullmatch('[a-zA-Z0-9_]+',name):
                self.post(nativeOpen=q.get('token'))
                get_messages_controller().openByUserName(name)
                return
            if not mid and code.startswith(('g','c')) and meta[0]==code:
                self.post(nativeOpen=q.get('token'))
                Browser.openInExternalApp(None,'tg://chat?id=-'+('100' if code[0]=='c' else '')+code[1:])
                return
        win=self.window
        token=q.get('token')
        def deliver(**payload):
            if self.window is win and active()==a and not self.quit.is_set():
                self.post(preview=token,code=code,mid=mid,**payload)
        if time.time()<self.preview_at or (self.sync_status or {}).get('limited'):
            deliver(issue='wait')
            return
        peer=self.peers[1].get(code) if self.peers[0]==a else None
        if not peer:
            peer=get_messages_controller().getInputPeer(d)
        if type(peer).__name__=='TL_inputPeerEmpty' or (type(peer).__name__!='TL_inputPeerSelf' and code_of(peer)!=code):
            deliver(issue='peer')
            return
        # No message content goes into SQLite or the report cache.
        self.preview_at=time.time()+1
        older=bool(q.get('older'))
        req=TLRPC.TL_messages_getHistory(peer=peer,offset_id=mid,offset_date=0,add_offset=-10 if mid and not older else 0,
                                         limit=21,max_id=0,min_id=0,hash=0)
        def done(res,err):
            if err or not hasattr(res,'messages'):
                flood=re.search(r'FLOOD(?:_PREMIUM)?_WAIT_([0-9]+)',str(getattr(err,'text','')))
                if flood:
                    self.preview_at=time.time()+int(flood[1])+3
                    self.tasks.put((dict(op='flood',a=a,until=self.preview_at),None))
                deliver(issue='wait' if flood else 'peer')
                return
            try:
                items=[]
                for m in res.messages:
                    if type(m).__name__!='TL_message' or code_of(m.peer_id)!=code:
                        continue
                    row=history_event(a,meta,m)
                    if row:
                        items.append([m.id,m.date,bool(m.out),row[5],str(m.message or '')[:4096]])
                deliver(items=items[::-1],older=older)
            except Exception:
                deliver(issue='peer')
        if not send_request(req,done):
            deliver(issue='peer')

    def read_views(self):
        self.ready.wait()
        if self.quit.is_set():
            return
        st=Store.__new__(Store)
        st.reader=True
        st.defer_count=True
        cache=ViewCache()
        try:
            st.db=db=sqlite3.connect(os.path.join(self.folder,'analytics.db'),timeout=5)
            st.publisher=sqlite3.connect(os.path.join(self.folder,'analytics.db'),timeout=.03)
            st.publisher.execute('pragma synchronous=NORMAL')
            db.execute('pragma query_only=ON')
            db.execute('pragma cache_size=-16384')
            while not self.quit.is_set():
                q=self.views.get()
                if not q:
                    break
                if self.latest is not q:
                    continue
                try:
                    deadline=(q.get('enqueuedAt',time.monotonic())+58) if q.get('page')=='Reports' else float('inf')
                    db.set_progress_handler(lambda:int(self.quit.is_set() or self.latest is not q or time.monotonic()>deadline),5000)
                    db.execute('begin')
                    self.reading=True
                    q["syncing"]=self.syncing
                    st.from_disk=False
                    st.stage=lambda phase:self.post(checkStage=phase,request=q.get('seq'),a=q['a']) if self.latest is q else None
                    result=view_snapshot(st,q,cache)
                    if q.get('private'):
                        result['data']=anonymize(db,result['a'],result['data'],result['cfg']['lang'])
                        if result.get('comparison'):
                            prev=result['comparison']
                            prev['data']=anonymize(db,result['a'],prev['data'],result['cfg']['lang'])
                        names={r['c']:r['name'] for r in result['data']['rows']}
                        if 'milestones' in result['extra']:
                            result['extra']['milestones']=[[n,d,c,mid,names.get(c,'—'),t,k] for n,d,c,mid,_,t,k in result['extra']['milestones']]
                        result['journal'].update(notes=[],goals=[])
                        result['lexicon']=dict(enabled=False)
                        result['chats']=[]
                        result['legacy']=[]
                    if result['health']:
                        result['health'].update(queue=self.live.qsize(),views=self.views.qsize(),
                            backups=[[n,os.path.getsize(os.path.join(self.folder,n))] for n in snapshots(self.folder)],
                            schedule=st.get('schedule',0))
                    if self.latest is q:
                        fingerprint = sha256(json.dumps(
                            result, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
                        if fingerprint == q.get('known') and not self.failure:
                            result = dict(unchanged=True, a=result['a'])
                        else:
                            result['fingerprint'] = fingerprint
                        if self.latest is not q:
                            continue
                        self.post(**result,seq=q.get('seq'),job=self.sync_status,warning=self.failure)
                        if not q.get('private') and q.get('photoOwner')!=result['a']:
                            self.send_photos(result['a'])
                        if result.get('health') and result['health']['messages'] is None and self.latest is q:
                            try:
                                n=db.execute('select count(*) from msg where a=?',(q['a'],)).fetchone()[0]
                                if self.latest is q:
                                    write_piece(st,q['a'],'count',st.count_token,n)
                                    self.post(healthCount=n,request=q.get('seq'),a=q['a'])
                            except sqlite3.Error:
                                pass
                except Exception as exc:
                    if self.latest is q:
                        self.post(error='TimeoutError' if q.get('page')=='Reports' and time.monotonic()>deadline else type(exc).__name__,seq=q.get('seq'))
                finally:
                    self.reading=False
                    db.set_progress_handler(None,0)
                    db.rollback()
        except Exception as exc:
            self.failure=type(exc).__name__
            self.post(error=self.failure)
        finally:
            if hasattr(st,'publisher'):
                st.publisher.close()
            if hasattr(st,'db'):
                st.db.close()

    def flush(self):
        rows=[]
        while len(rows)<1000:
            try:
                rows.append(self.live.get_nowait())
            except Empty:
                break
        if rows:
            batch=[]
            paused={}
            for item in rows:
                a=item['owner'] if isinstance(item,dict) else item[0]
                if a not in paused:
                    paused[a]=self.st.filters(a)['pause']
                if paused[a]:
                    continue
                if isinstance(item,dict):
                    self.st.add(batch)
                    batch.clear()
                    self.st.remove_messages(a,item['code'],item['ids'])
                else:
                    batch.append(item)
            self.st.add(batch)

    def loop(self):
        try:
            self.st=Store(os.path.join(self.folder,'analytics.db'))
            self.ready.set()
            self.text_accounts=self.st.get('textOptIn',[])
            self.paused=self.st.cfg['pause']
            self.st.db.set_progress_handler(lambda:int(self.quit.is_set() and self.busy),10000)
            while not self.quit.is_set():
                try:
                    delay=self.photo_after-time.time()
                    timeout=max(.01,delay) if self.window and self.visible[1] and 0<delay<1 else 1.
                    task=self.tasks.get(timeout=timeout)
                except Empty:
                    task=None
                try:
                    self.flush()
                    self.pump_photo()
                    if self.st.today!=date.today():
                        self.st.prune()
                    if not task and time.time()>self.next_backup:
                        self.next_backup=time.time()+3600
                        days=self.st.get('schedule',0)
                        if days in (1,7) and time.time()-self.st.get('lastAuto',0)>=86400*days:
                            dest=snapshot(self.st.db,self.folder,self.quit.is_set,True)
                            owned=self.st.get('autoFiles',[])+[os.path.basename(dest)]
                            with self.st.db:
                                self.st.put('lastAuto',int(time.time()))
                                self.st.put('autoFiles',owned[-3:])
                            for name in owned[:-3]:
                                if name.startswith('GA-auto-') and name in snapshots(self.folder):
                                    os.remove(os.path.join(self.folder,name))
                    if task and not self.quit.is_set():
                        self.busy=True
                        self.cancel.clear()
                        self.handle(*task)
                except InterruptedError:
                    self.post(done=True,cancelled=True)
                except Exception as exc:
                    self.failure=type(exc).__name__
                    self.post(error=self.failure)
                finally:
                    self.busy=False
            while not self.live.empty():
                self.flush()
        except Exception as exc:
            self.failure=type(exc).__name__
            self.post(error=self.failure)
        finally:
            if hasattr(self,'st'):
                self.st.db.close()

    def handle(self,q,path):
        st=self.st
        db=st.db
        op,a=q['op'],q['a']
        lo=date.fromisoformat(q['lo']) if q.get('lo') else date(2013,1,1)
        hi=date.fromisoformat(q['hi']) if q.get('hi') else date.today()
        if lo>hi or lo<date(2013,1,1) or hi>date.today()+366*DAY:
            raise ValueError('date')
        if q.get('private') and op in ('archive','backup','legacy','restore','snapshot','recover','healthExport','full','history','jsonImport','photos','metadata','dialogs'):
            self.post(error='privacy')
            return
        if op=='basic' and a:
            with db:
                st.put('basic:'+str(a),q['basic'] is True)
            return
        if op=='setup' and a and not q.get('private'):
            policy=collection(q['policy'])
            speed=q['mode']
            if not re.fullmatch('auto|eco|normal|fast|custom-(?:[1-9]|10)',speed) or q['color'] not in ('mono','blue','mint','violet','peach','rose') or q['lang'] not in ('ru','en') or q['theme'] not in ('light','dark','graphite'):
                raise ValueError('setup')
            owner=':'+str(a)
            with db:
                st.put('collection'+owner,policy)
                st.put('welcome'+owner,True)
                st.put('basic'+owner,q['basic'] is True)
                st.put('importSpeed'+owner,speed)
                st.put('filters'+owner,dict(st.filters(a),lang=q['lang'],theme=q['theme']))
                st.put('appearance'+owner,dict(st.get('appearance'+owner,st.get('appearance',{})),color=q['color']))
            self.post(done=True)
            return
        if op=='metadata':
            if not a or a!=q.get('active') or q.get('private') or q.get('confirm') is not True:
                self.post(error='account')
                return
            policy=st.get('collection:'+str(a),None) or collection({})
            if policy['mode']=='select' and not policy['extra']:
                self.post(error='scope')
                return
            return self.metadata_job(a,q.get('c',''),lo,hi,q.get('limit'))
        if op=='forget' and q.get('confirm') is True and a:
            code=q.get('code')
            if not isinstance(code,str) or not code and q.get('account') is not True:
                raise ValueError('scope')
            st.forget(a,code)
            self.text_accounts=st.get('textOptIn',[])
            self.sync_status=None
            self.peers=(None,{})
            self.publish_photos(a,{})
            self.post(done=True)
            return
        if op=='lexicon' and a and q.get('confirm') is True:
            users=set(st.get('textOptIn',[]))
            with db:
                if q.get('enable') is True:
                    users.add(a)
                else:
                    users.discard(a)
                    db.execute('delete from vocabulary where a=?',(a,))
                st.put('textOptIn',sorted(users))
            self.text_accounts=tuple(users)
            self.post(done=True,localSave=True)
            return
        if op=='inbox':
            key='inbox:'+str(a)
            box=st.get(key,dict(items=[]))
            with db:
                if q.get('action')=='welcome':
                    st.put('basic:'+str(a),st.get('basic:'+str(a),True))
                    st.put('welcome:'+str(a),True)
                elif q.get('action')=='clear' and q.get('confirm') is True:
                    box.update(items=[],unread=False)
                elif q.get('action')=='releaseSeen':
                    box['seenVersion']='2.0.0'
                elif q.get('action')=='read':
                    box['unread']=False
                elif q.get('action')=='mute':
                    box['muted']=not box.get('muted')
                st.put(key,box)
            self.post(done=True,localSave=True)
            return
        if op=='eras':
            save_eras(st,a,q['items'])
            self.post(done=True,localSave=True)
            return
        if op=='groupEdit':
            st.change_group(a,q)
            self.post(done=True,localSave=True)
            return
        if op=='template':
            if q.get('private'):
                raise ValueError('privacy')
            st.save_template(a,q['template'])
            self.post(done=True,localSave=True)
            return
        if op=='navigation':
            st.save_navigation(a,q['layout'])
            self.post(done=True,localSave=True)
            return
        if op=='dashboard':
            layout=q['layout']
            clean={}
            for key in ('order','wide','hidden'):
                values=layout[key]
                if not isinstance(values,list) or len(values)>14 or any(type(i)!=int or not 0<=i<14 for i in values):
                    raise ValueError('layout')
                clean[key]=list(dict.fromkeys(values))
            if len(clean['order'])!=14 or len(clean['hidden'])>=14:
                raise ValueError('layout')
            with db:
                st.put('layout:'+str(a),clean)
            self.post(done=True,localSave=True)
            return
        if op=='model':
            with db:
                st.put('model:'+str(a),model_settings(q['model']))
            self.post(done=True,localSave=True)
            return
        if op=='rules':
            with db:
                st.put('rules:'+str(a),rules(q['rules']))
            self.post(done=True,localSave=True)
            return
        if op=='entry':
            if q.get("kind")=="achievement":
                achievement_update(st,a,q)
            else:
                save_entry(st,a,q)
            self.post(done=True,localSave=True)
            return
        if op=='healthExport':
            dest=os.path.join(self.folder,'Health-'+str(time.time_ns())+'.json')
            report=diagnostics(st,a)
            with open(dest,'x',encoding='utf-8') as f:
                json.dump(report,f,indent=2)
            self.post(done=True,path=dest)
            return
        if op=='snapshot':
            dest=snapshot(db,self.folder,lambda:self.cancel.is_set() or self.quit.is_set())
            st.notice(a,'backup')
            self.post(done=True,path=dest,refreshHealth=True)
            return
        if op=='schedule' and q.get('days') in (0,1,7):
            with db:
                st.put('schedule',q['days'])
            self.next_backup=0
            self.post(done=True)
            return
        if op=='recover' and q.get('confirm') is True:
            restore_snapshot(st,self.folder,q['name'],self.cancel.is_set)
            self.text_accounts=st.get('textOptIn',[])
            self.paused=st.cfg['pause']
            self.sync_status=None
            self.publish_photos(a,{})
            self.post(done=True)
            return
        if op=='flood':
            with db:
                for k in ('wait','floodUntil'):
                    st.put(k,max(q['until'],st.get(k,0)))
            return
        if op=='pin':
            k='pins:'+str(a)
            pins=st.get(k,[])
            code=q['c']
            if code in pins:
                pins.remove(code)
            elif re.fullmatch('[ugc][1-9][0-9]{0,14}',code) and db.execute('select 1 from chat where a=? and c=?',(a,code)).fetchone():
                pins.append(code)
            with db:
                st.put(k,pins)
            self.post(pinUpdate=pins,a=a)
            return
        if op=='style' or (op=='settings' and q.get('style')):
            v=q['style']
            if v.get('color') not in ('mono','blue','mint','violet','peach','rose') or v.get('size') not in ('normal','dense','large'):
                raise ValueError('style')
            motion=v.get('motion','full')
            theme=q.get('theme')
            if motion not in ('off','minimal','medium','full') or theme not in (None,'light','dark','graphite'):
                raise ValueError('style')
            with db:
                st.put('appearance:'+str(a),dict(color=v['color'],size=v['size'],motion=motion,
                    compact=bool(v.get('compact')),snow=bool(v.get('snow')),snowOpacity=min(80,max(10,v.get('snowOpacity',45))) if type(v.get('snowOpacity')) is int else 45))
                if theme:
                    st.put('filters:'+str(a),dict(st.filters(a),theme=theme))
            if op=='style':
                self.post(styled=True,a=a,quiet=q.get('quiet',False))
                return
        if op=='photos':
            self.syncing=True
            try:
                AvatarRefresh(self,a).run()
            finally:
                self.syncing=False
            return
        if op=='full':
            self.syncing=True
            job=FullImport(self,a)
            if job.policy['depth']=='new':
                self.syncing=False
                self.post(error='scope')
                return
            self.import_job=job
            try:
                job.set_mode(q.get('mode'))
                job.run()
            except InterruptedError:
                job.show(stage='stopped')
            except Exception as exc:
                reason=str(exc) if type(exc) is RuntimeError and str(exc) in ('dialogs','account','blocked','responses','request') else type(exc).__name__
                job.show(stage='error',reason=reason)
            finally:
                self.import_job=None
                self.local_dialogs=[]
                self.syncing=False
            return
        if op in ('clear','reset','settings','restore'):
            self.sync_status=None

        if op=='settings':
            st.configure_account(a,q['cfg'])
        elif op=='clear' and q.get('confirm') and a:
            st.clear(a,stamp(lo),stamp(hi+DAY))
            with db:
                db.execute("delete from kv where k glob ?",("slice:"+str(a)+":*",))
                db.execute("delete from kv where k like ?",('full:'+str(a)+':%',))
        elif op=='reset' and q.get('confirm'):
            st.clear()
            self.peers=(None,{})
            self.publish_photos(a,{})
        elif op in ('backup','csv','json','png','pdf'):
            if op in ('csv','json') and not q.get('lo') and not q.get('c') and q.get('scope')!='channel':
                first=conversation_start(db,a)
                if first:
                    lo=min(hi,datetime.fromtimestamp(first).date())
            dest=save_file(st,self.folder,op,q['image'] if op in ('png','pdf') else a,lo,hi,self.cancel.is_set,q.get('scope'),q.get('private') is True,q.get('group'),q.get('c'))
            self.post(done=True,path=dest)
            return
        elif op=='restore' and path and q.get('confirm'):
            restore(st,path,self.cancel.is_set)
        elif op=='legacy' and path:
            if os.path.getsize(path)>4000000:
                raise ValueError('legacy')
            with open(path,encoding='utf-8-sig') as f:
                st.legacy(json.load(f))
        elif op=='archive' and path:
            self.archive_path=path
            self.read_json(a,lo,hi,None)
            return
        elif op in ('history','jsonImport') and a and q.get('codes'):
            codes=list(dict.fromkeys(q['codes']))
            if not all(re.fullmatch('[ugc][1-9][0-9]{0,14}',c) for c in codes):
                raise ValueError('chat')
            if op=='history':
                self.history(a,lo,hi,codes)
            else:
                self.read_json(a,lo,hi,set(codes))
            return
        else:
            raise ValueError('action')
        self.text_accounts=st.get('textOptIn',[])
        self.paused=st.cfg['pause']
        self.post(done=True)

    def read_json(self,a,lo,hi,selected):
        start,end=stamp(lo),stamp(hi+DAY)
        if selected and a!=self.archive_account:
            self.post(error='account')
            return
        choices={}
        rows=[]
        count=added=0
        with open(self.archive_path,encoding='utf-8-sig') as f:
            policy=self.st.get("collection:"+str(a),None) or collection({})
            reader=Archive(f,self.cancel.is_set)
            for meta,v in reader.read():
                if reader.owner and a!=reader.owner:
                    self.post(error='account')
                    return
                if v is None:
                    choices[meta[0]]=meta
                    continue
                count+=1
                if selected and meta[0] in selected and start<=int(v.get('date_unixtime') or 0)<end:
                    rows.append(collected(policy,desktop(a,meta,v,a in self.text_accounts),True))
                if count%2000==0:
                    added+=self.st.add(rows)
                    rows=[]
                    self.flush()
                    self.post(progress=[count,added])
        if not choices:
            raise ValueError('format')
        if selected:
            added+=self.st.add(rows)
            self.post(done=True,added=added)
        else:
            self.archive_account=a
            self.post(choices=list(choices.values()),source='jsonImport')

    def metadata_job(self,a,code,lo,hi,limit):
        if not re.fullmatch('[ugc][1-9][0-9]{0,14}',code) or limit not in (100,500,1000):
            raise ValueError('scope')
        scanned=changed=0
        while True:
            key,meta,rows=metadata_page(self.st,a,code,lo,hi,min(100,limit-scanned) or 1)
            if not rows or scanned>=limit:
                if not rows:
                    with self.st.db:
                        self.st.db.execute('delete from kv where k=?',(key,))
                self.post(done=True,metadata=[scanned,changed,bool(rows)],localSave=True)
                return
            delay=max(self.st.get('wait',0),self.st.get('floodUntil',0))-time.time()
            if delay>3:
                self.post(error='FLOOD_WAIT_'+str(int(delay)+1))
                return
            if self.cancel.wait(max(0,delay)) or self.quit.is_set():
                raise InterruptedError()
            with self.st.db:
                self.st.put('wait',time.time()+1.5)
            res,err,_=self.page_request(a,code,0,0,[r[0] for r in rows])
            if self.cancel.is_set() or self.quit.is_set():
                raise InterruptedError()
            if err or not isinstance(getattr(res,'messages',None),(list,tuple)):
                flood=re.search(r'FLOOD(?:_PREMIUM)?_WAIT_([0-9]+)',str(err))
                if flood:
                    with self.st.db:
                        self.st.put('floodUntil',time.time()+int(flood[1])+3)
                self.post(error='FLOOD_WAIT_'+flood[1] if flood else err if err in ('account','peer','blocked') else 'request')
                return
            changed+=store_metadata(self.st,a,key,meta,rows,res.messages)
            scanned+=len(rows)
            self.post(metaProgress=[scanned,changed])
            self.flush()

    def page_request(self,a,code,offset,end,ids=None):
        result=Queue()
        def ask():
            try:
                if self.cancel.is_set() or self.quit.is_set() or a!=active():
                    result.put((None,'account',None))
                    return
                d=dialog(code)
                meta,_=peer_meta(a,d)
                peer=get_messages_controller().getInputPeer(d)
                if meta[0]!=code or type(peer).__name__=='TL_inputPeerEmpty' or (ids and code_of(peer)!=code):
                    result.put((None,'peer',None))
                    return
                if ids:
                    batch=[TLRPC.TL_inputMessageID(id=i) for i in ids]
                    if code.startswith('c'):
                        if getattr(peer,'channel_id',None)!=int(code[1:]) or not getattr(peer,'access_hash',0):
                            result.put((None,'peer',None))
                            return
                        channel=TLRPC.TL_inputChannel(channel_id=peer.channel_id,access_hash=peer.access_hash)
                        req=TLRPC.TL_channels_getMessages(channel=channel,id=batch)
                    else:
                        req=TLRPC.TL_messages_getMessages(id=batch)
                else:
                    req=TLRPC.TL_messages_getHistory(peer=peer,offset_id=offset,offset_date=0 if offset else min(end,MAX_ID),
                        add_offset=0,limit=100,max_id=0,min_id=0,hash=0)
                def receive(res,err):
                    result.put((res,getattr(err,'text','error') if err else '',meta))
                if not send_request(req,receive):
                    result.put((None,'blocked',None))
            except Exception:
                result.put((None,'request',None))
        run_on_ui_thread(ask)
        for _ in range(900):
            if self.cancel.is_set() or self.quit.is_set():
                raise InterruptedError()
            try:
                return result.get(timeout=.1)
            except Empty:
                self.flush()
        raise TimeoutError()

    def history(self,a,lo,hi,codes):
        st=self.st
        start,end=stamp(lo),stamp(hi+DAY)
        count=added=0
        policy=st.get('collection:'+str(a),None) or collection({})
        if policy['depth']=='new':
            self.post(error='scope')
            return
        for num,code in enumerate(codes,1):
            key=f'cursor:{a}:{code}:{lo}:{hi}'
            if policy['mode']!='full' or policy['depth']!='all':
                key+=':'+json.dumps(policy,sort_keys=True)
            offset=st.get(key,0)
            while True:
                wait=max(0,st.get('wait',0)-time.time())
                if wait>2:
                    self.post(error='FloodWait '+str(int(wait)+1)+' s')
                    return
                if self.cancel.wait(wait) or self.quit.is_set():
                    raise InterruptedError()
                with st.db:
                    st.put('wait',time.time()+1.5)
                response,err,meta=self.page_request(a,code,offset,end)
                if err:
                    flood=re.search(r'FLOOD(?:_PREMIUM)?_WAIT_(\d+)',str(err))
                    if flood:
                        with st.db:
                            st.put('wait',time.time()+int(flood[1])+2)
                    self.post(error=err if re.fullmatch('[A-Za-z0-9_]{1,60}',str(err)) else 'request')
                    return
                messages=response.messages
                count+=len(messages)
                rows=[history_event(a,meta,m,a in self.text_accounts) for m in messages if start<=int(getattr(m,'date',0) or 0)<end]
                added+=st.add(rows)
                self.flush()
                self.post(progress=[count,added,num,len(codes)])
                nxt=min((m.id for m in messages if m.id>0),default=0)
                finished=not nxt or any(0<(getattr(m,'date',0) or 0)<start for m in messages)
                if not finished and offset and nxt>=offset:
                    raise ValueError('pagination')
                offset=0 if finished else nxt
                with st.db:
                    st.put(key,offset)
                if finished:
                    break
        self.post(done=True,added=added)

