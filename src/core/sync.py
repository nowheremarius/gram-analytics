from imports import *
from health import *
from collections import deque
from queue import Queue, Empty
from android_utils import run_on_ui_thread
from client_utils import get_user_config, send_request
from org.telegram.tgnet import TLRPC


def code_of(peer):
    for prefix,key in [('u','user_id'),('c','channel_id'),('g','chat_id')]:
        ident=getattr(peer,key,None)
        if ident:
            return prefix+str(ident)
    return ''


def directory_entry(a,item):
    typ=type(item).__name__
    ident=item.id
    if typ=='TL_user':
        name=' '.join(filter(None,[item.first_name,item.last_name]))
        cat='saved' if a==ident else 'bot' if item.bot else 'person'
        peer=TLRPC.TL_inputPeerSelf() if ident==a else TLRPC.TL_inputPeerUser(user_id=ident,access_hash=item.access_hash or 0)
        return ('u'+str(ident),cat,label(name)),peer
    if typ=='TL_channel':
        peer=TLRPC.TL_inputPeerChannel(channel_id=ident,access_hash=item.access_hash or 0)
        return ('c'+str(ident),'group' if item.megagroup else 'channel',label(item.title)),peer
    if typ=='TL_chat':
        return ('g'+str(ident),'group',label(item.title)),TLRPC.TL_inputPeerChat(chat_id=ident)


class FullImport:
    """One user-initiated pass. Only numeric cursors survive process shutdown."""
    def __init__(self,plugin,a):
        self.p=plugin
        self.a=a
        self.store=plugin.st
        self.status=dict(a=a,stage='dialogs',total=0,complete=0,scanned=0,added=0,failed=0,wait=0,partial=False)
        self.dialogs={}
        self.archive_codes=set()
        self.photos={}
        self.next_notice=0
        self.last_live=0

        self.controls=Queue()
        self.mode='auto'
        self.delay=1.0
        self.clean=0
        self.paused=False
        self.rows=[]
        self.positions={}
        self.deferred=None
        self.last_commit=time.perf_counter()
        self.policy=self.store.get('collection:'+str(a),None) or collection({})
        self.unknown=set()
        self.processed={}
        self.server_totals={}
        self.pending_scans=0
        self.size_at=-1e9
        self.samples=deque()
        self.remaining={}
        self.counts={}
        self.breakdown=None
        self.local={}
        self.resume_at=0
        self.active_codes=set()
        self.status.update(mode=self.mode,interval=self.delay,paused=False,retries=0,limited=False)

    def set_mode(self,mode):
        modes={'eco':1.5,'normal':1.0,'fast':.7,'auto':1.0}
        if isinstance(mode,str) and re.fullmatch('custom-(?:[1-9]|10)',mode):
            modes[mode]=int(mode[7:])
        if mode not in modes:
            return
        self.mode=mode
        self.delay=modes[mode]
        self.clean=0
        with self.store.db:
            self.store.put('importSpeed:'+str(self.a),mode)

    def tune(self,seconds,error=False):
        if self.mode!='auto':
            return
        if error or seconds>3:
            self.delay=min(3.,max(1.5 if error else 1.,self.delay*1.6))
            self.clean=0
        elif seconds<1.5:
            self.clean+=1
            if self.clean>=6:
                self.delay=max(.5,round(self.delay-.1,2))
                self.clean=0
        else:
            self.clean=0

    def show(self,**change):
        s=self.status
        s.update(change)
        now=time.perf_counter()
        while self.samples and self.samples[0][0]<now-3600:
            self.hour_base=self.samples.popleft()[1]
        pending=self.pending_scans+(len(self.deferred[1]) if self.deferred else 0)
        s.update(import_progress(s,self.remaining,self.unknown,self.active_codes,pending))
        left=s['remaining']
        rate,eta=forecast(self.samples,now,s['scanned'],self.resume_at,left,bool(left))
        if now-self.size_at>15 or s['stage'] in ('finished','stopped','error'):
            self.size_at=now
            s['mb']=round(self.store.db.execute('pragma page_count').fetchone()[0]*
                          self.store.db.execute('pragma page_size').fetchone()[0]/1048576,1)
        busy=s['stage'] in ('dialogs','history')
        if not busy or self.paused or s['wait']:
            rate=0
        if not busy:
            s.update(wait=0,elapsed=0,paused=False,limited=False)
        s.update(interval=round(self.delay,2),mode=self.mode,paused=busy and self.paused,
                 rate=round(rate,1),hour=s['scanned']-getattr(self,'hour_base',0),
                 known=len(self.counts),
                 eta=eta if rate else None)
        update=dict(s)
        if self.dialogs and s['stage']!='dialogs' and (not busy or len(self.counts)==len(self.dialogs) or self.breakdown):
            previous=self.breakdown
            self.breakdown=sorted(((self.dialogs[k][0][2] or k,v) for k,v in self.counts.items() if v),key=lambda x:-x[1])
            if previous!=self.breakdown:
                update['counts']=self.breakdown
        if s['stage'] in ('finished','stopped','error') and 'stage' in change:
            category='partial' if s['stage']=='finished' and (s['failed'] or s['partial']) else s['stage']
            self.store.notice(self.a,category,s['added'])
        self.p.sync_status=dict(s,counts=self.breakdown)
        self.p.post(sync=update)

    def commit(self):
        if not self.positions:
            return
        # If the plugin is unloading, let this final short transaction finish.
        if getattr(self.p,'quit',None) and self.p.quit.is_set():
            self.store.db.set_progress_handler(None,0)
        self.status['added']+=self.store.add(self.rows,checkpoints=self.positions)
        self.pending_scans=0
        self.rows.clear()
        self.positions.clear()
        self.last_commit=time.perf_counter()

    def consume(self):
        if self.deferred:
            meta,messages,key,cursor=self.deferred
            batch=[history_event(self.a,meta,m,self.a in getattr(self.p,'text_accounts',())) for m in messages if getattr(m,'date',0)]
            self.rows.extend(row for row in batch if collected(self.policy,row,True))
            self.deferred=None
            self.pending_scans+=len(messages)
            self.positions[key]=cursor
        cap={'eco':300,'normal':800,'fast':1500}.get(self.mode,500 if self.delay>1 else 1000)
        if getattr(self.p,'reading',False):
            cap=min(cap,300)
        if len(self.rows)>=cap or len(self.positions)>=100 or time.perf_counter()-self.last_commit>=12:
            self.commit()

    def service(self):
        p=self.p
        while True:
            if p.quit.is_set() or p.cancel.is_set():
                raise InterruptedError()
            while not self.controls.empty():
                mode,paused=self.controls.get_nowait()
                if mode:
                    self.set_mode(mode)
                if isinstance(paused,bool):
                    self.paused=paused
                    if paused:
                        self.consume()
                        self.commit()
                    else:
                        self.resume_at=time.perf_counter()
                        self.samples.append((self.resume_at,self.status["scanned"]))
                self.show()
            if time.perf_counter()-self.last_commit>=12:
                self.consume()
            if not self.paused and self.status['stage']=='history' and p.window:
                p.pump_photo()
            if self.paused or time.perf_counter()-self.last_live>=3:
                p.flush()
                self.last_live=time.perf_counter()
            try:
                task=p.tasks.get_nowait()
            except Empty:
                task=None
            if task:
                if task[0]['op'] in ('basic','style','flood','pin','png','pdf','entry','rules','model','dashboard','inbox','groupEdit','eras','navigation','template'):
                    try:
                        p.handle(*task)
                    except Exception as exc:
                        p.post(error=type(exc).__name__)
                else:
                    p.post(error='busy')
            if not self.paused:
                return
            p.cancel.wait(.2)

    def wait_for_reply(self,q):
        # The client may keep requests pending through a network outage or sleep.
        # Always check the queue before timing out, even after a long suspension.
        start=time.monotonic()
        notice=15
        while True:
            self.service()
            try:
                reply=q.get(timeout=.35)
                if self.status.get('elapsed'):
                    self.show(elapsed=0)
                return reply
            except Empty:
                elapsed=int(time.monotonic()-start)
                if elapsed>=3600:
                    self.show(elapsed=0)
                    return None,'TIMEOUT'
                if elapsed>=notice:
                    self.show(elapsed=elapsed)
                    notice=elapsed+10

    def request(self,req):
        retries=0
        while True:
            self.service()
            wait=max(self.store.get('wait',0),self.store.get('floodUntil',0))-time.time()
            if wait>2 and (self.status['wait'] or wait>3):
                self.consume()
                self.commit()
            while wait>0:
                if wait>2 and (self.status['wait'] or wait>3) and time.time()>=self.next_notice:
                    self.show(wait=int(wait)+1,limited=self.store.get('floodUntil',0)>time.time())
                    self.next_notice=time.time()+5
                self.p.cancel.wait(min(wait,.4))
                self.service()
                wait=max(self.store.get('wait',0),self.store.get('floodUntil',0))-time.time()
            if self.status['wait']:
                self.resume_at=time.perf_counter()
                self.samples.append((self.resume_at,self.status['scanned']))
                self.show(wait=0,limited=False,retrying=False)
            q=Queue()
            def ask(q=q):
                try:
                    if self.p.quit.is_set() or self.p.cancel.is_set() or int(get_user_config().getClientUserId())!=self.a:
                        q.put((None,'account'))
                        return
                    def callback(res,err):
                        q.put((res,str(getattr(err,'text','error')) if err else ''))
                    if not send_request(req,callback):
                        q.put((None,'blocked'))
                except Exception:
                    q.put((None,'request'))
            with self.store.db:
                self.store.put('wait',time.time()+self.delay)
            started=time.perf_counter()
            run_on_ui_thread(ask)
            # One request in flight. Decode the preceding page and commit while waiting.
            self.consume()
            res,err=self.wait_for_reply(q)
            self.tune(time.perf_counter()-started,bool(err))
            if not err:
                return res
            if err in ('account','blocked','request'):
                raise RuntimeError(err)
            flood=re.search(r'FLOOD(?:_PREMIUM)?_WAIT_(\d+)',err)
            if flood:
                seconds=int(flood[1])+3
                with self.store.db:
                    self.store.put('wait',time.time()+seconds)
                    self.store.put('floodUntil',time.time()+seconds)
                self.show(wait=seconds,limited=True,retrying=False)
                continue
            if retries<6 and (err.startswith(('TIMEOUT','NETWORK_','CONNECTION_','INTERNAL','RPC_CALL_FAIL','MSG_WAIT_FAILED','RPC_MCGET_FAIL','SERVER_ERROR')) or err=='error'):
                retries+=1
                seconds=min(120,4*2**(retries-1))
                with self.store.db:
                    self.store.put('wait',time.time()+seconds)
                self.show(wait=seconds,retries=self.status['retries']+1,retrying=True)
                continue
            if err=='TIMEOUT':
                raise TimeoutError()
            self.status['lastError']=err if re.fullmatch('[A-Z0-9_]{1,60}',err) else 'response'
            return None

    def list_folder(self,folder):
        dt=mid=0
        peer=TLRPC.TL_inputPeerEmpty()
        seen=set()
        while True:
            res=self.request(TLRPC.TL_messages_getDialogs(folder_id=folder,exclude_pinned=bool(mid),
                offset_date=dt,offset_id=mid,offset_peer=peer,limit=100,hash=0))
            if res is None:
                self.status['partial']=True
                break
            entities={}
            peers={}
            for item in [*res.users,*res.chats]:
                entry=directory_entry(self.a,item)
                if entry:
                    entities[entry[0][0]]=entry
                    peers[entry[0][0]]=item
            times={(code_of(getattr(m,'peer_id',None)),m.id):getattr(m,'date',0) for m in res.messages}
            pivot=None
            for d in res.dialogs:
                if type(d).__name__!='TL_dialog':
                    continue
                code=code_of(d.peer)
                if code not in entities:
                    self.status['partial']=True
                    continue
                meta,ip=entities[code]
                photo=getattr(peers[code],'photo',None)
                if (not getattr(peers[code],'deleted',False) and getattr(photo,'photo_id',None)
                        and getattr(photo,'dc_id',None)):
                    self.photos[code]=(ip,photo.photo_id,photo.dc_id)
                self.dialogs[code]=(meta,ip,d.top_message)
                if folder==1:
                    self.archive_codes.add(code)
                stamp_=times.get((code,d.top_message))
                if not d.pinned and stamp_:
                    pivot=(stamp_,d.top_message,ip,code)
            self.show(total=len(self.dialogs))
            if not res.dialogs or type(res).__name__=='TL_messages_dialogs':
                break
            if not pivot or (pivot[3],pivot[1]) in seen:
                self.status['partial']=True
                break
            dt,mid,peer,code=pivot
            seen.add((code,mid))

    def save_archive(self):
        if not self.status['partial']:
            with self.store.db:
                self.store.put('archiveCodes:'+str(self.a),sorted(self.archive_codes))

    def run(self):
        try:
            self.scan()
        finally:
            # Never advance a page cursor without committing the same page.
            try:
                self.consume()
            finally:
                self.commit()
        if self.policy['mode']=='full' and self.policy['depth']=='all' and not self.status['failed'] and not self.status['partial'] and not self.store.filters(self.a)['days'] and not self.store.get('incomplete:'+str(self.a)):
            with self.store.db:
                self.store.put('complete:'+str(self.a),int(time.time()))
                if self.proven_empty_directory and not self.local and not self.status['scanned'] and not self.store.get('achievementEgg:'+str(self.a)) and not self.store.db.execute('select 1 from msg where a=? limit 1',(self.a,)).fetchone():
                    self.store.put('achievementEgg:'+str(self.a),'ready')
        self.show(stage='finished')

    def scan(self):
        if self.policy['depth']=='new':
            raise ValueError('depth')
        self.local=dict(self.store.db.execute('select c,count(*) from msg where a=? group by c',(self.a,)))
        saved=sum(self.local.values())
        self.show(saved=saved)
        for folder in (0,1):
            self.list_folder(folder)
        self.save_archive()
        self.p.peers=(self.a,{k:v[1] for k,v in self.dialogs.items()})
        self.p.publish_photos(self.a,self.photos)
        for meta,peer,top in self.p.local_dialogs:
            self.dialogs.setdefault(meta[0],(meta,peer,top))
        if not self.dialogs and self.status['partial']:
            raise RuntimeError('dialogs')
        # Filtering out every chat or skipping an existing import cursor does not prove an empty account.
        self.proven_empty_directory=(not any(v[2] for v in self.dialogs.values()) and
            not self.policy.get('omit') and set(self.policy.get('cats',()))==set(CATEGORIES) and
            not any(self.store.filters(self.a).get(k) for k in ('exclude','skip','hide','days')))
        self.dialogs={k:v for k,v in self.dialogs.items() if accepts_chat(self.policy,k,v[0][1])}
        pending=deque()
        for code,(meta,peer,top) in self.dialogs.items():
            key=position_key(self.a,code,meta[1],self.policy)
            try:
                checkpoint=self.store.get(key,[0,0,0])
            except ValueError:
                checkpoint=None
            if not valid_cursor(checkpoint):
                self.status['failed']+=1
                self.show(lastError='checkpoint')
                continue
            high,offset,target=checkpoint
            self.counts[code]=0
            if not offset and high>0 and high>=top:
                self.status['complete']+=1
                continue
            self.active_codes.add(code)
            self.counts.pop(code,None)
            pending.append((code,high,offset,target))
        self.show(stage='history',total=len(self.dialogs))
        self.samples.append((time.perf_counter(),0))
        consecutive=0
        while pending:
            code,high,offset,target=pending.popleft()
            meta,peer,top=self.dialogs[code]
            res=self.request(TLRPC.TL_messages_getHistory(peer=peer,offset_id=offset,offset_date=0,
                add_offset=0,limit=100,max_id=0,min_id=high,hash=0))
            if res is None:
                self.status['failed']+=1
                consecutive+=1
                self.show()
                if consecutive>=10:
                    raise RuntimeError('responses')
                continue
            consecutive=0
            messages=res.messages
            self.status['scanned']+=len(messages)
            self.samples.append((time.perf_counter(),self.status['scanned']))
            count=getattr(res,'count',None)
            absolute=getattr(res,'offset_id_offset',None)
            checked=self.processed.get(code,0)
            self.processed[code]=checked+len(messages)
            # Server offsets already include pages scanned before this run.
            # A local row count cannot stand in for an offset after filtering.
            left=None
            if (self.policy['depth']!='range' and not high and type(count) is int
                    and count>=0 and not getattr(res,'inexact',False)):
                if type(absolute) is int and 0<=absolute<=count and (not offset or absolute>0):
                    left=count-absolute
                elif not offset:
                    left=count
                elif code not in self.unknown and code in self.remaining:
                    # Without a fresh offset, a changed total invalidates the previous estimate.
                    if self.server_totals.get(code)==count:
                        left=self.remaining[code]
                self.server_totals[code]=count
            self.remaining[code]=max(0,(left or 0)-len(messages))
            if left is None or left<len(messages):
                self.unknown.add(code)
            else:
                self.unknown.discard(code)
                self.counts[code]=self.processed[code]+self.remaining[code]
            ids=[m.id for m in messages if m.id>0]
            nxt=min(ids,default=0)
            if offset and nxt and nxt>=offset:
                self.status['failed']+=1
                self.show(lastError='pagination')
                continue
            target=max(target,max(ids,default=0))
            key=position_key(self.a,code,meta[1],self.policy)
            past=self.policy['depth']=='range' and any(0<(getattr(m,'date',0) or 0)<self.policy['start'] for m in messages)
            if not past and nxt and nxt>high+1 and type(res).__name__!='TL_messages_messages':
                if self.remaining[code]==0:
                    self.unknown.add(code)
                cursor=[high,nxt,target]
                pending.append((code,*cursor))
            elif target and target<top and offset:
                cursor=[target,0,0]
                self.remaining.pop(code,None)
                pending.append((code,*cursor))
            else:
                cursor=[max(target,high),0,0]
                self.status['complete']+=1
                self.unknown.discard(code)
                self.remaining[code]=0
                self.counts[code]=self.processed[code]
            if code in self.unknown or code not in self.remaining:
                self.counts.pop(code,None)
            self.consume()
            self.deferred=(meta,messages,key,cursor)
            if not pending or time.time()>=self.next_notice:
                self.show()
                self.next_notice=time.time()+1

class AvatarRefresh(FullImport):
    def tune(self,seconds,error=False):
        self.delay=1.5

    def __init__(self,plugin,a):
        super().__init__(plugin,a)
        self.delay=1.5

    def show(self,**change):
        self.status.update(change)
        self.p.post(progress=[len(self.dialogs),len(self.photos)])

    def run(self):
        for folder in (0,1):
            self.list_folder(folder)
        self.save_archive()
        if self.status['partial'] and not self.dialogs:
            raise RuntimeError('dialogs')
        self.p.peers=(self.a,{k:v[1] for k,v in self.dialogs.items()})
        self.p.publish_photos(self.a,self.photos)
        self.p.post(photoDone=len(self.photos),partial=self.status['partial'])
