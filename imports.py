from core import *
from details import *


class Archive:
    """Read Desktop JSON in bounded chunks. Decode one message at a time."""
    def __init__(self, stream, cancelled):
        self.stream=stream
        self.cancelled=cancelled
        self.buf=''
        self.pos=0
        self.decoder=json.JSONDecoder()
        self.owner=0

    def fill(self):
        if self.cancelled():
            raise InterruptedError()
        chunk=self.stream.read(65536)
        if not chunk or len(self.buf)-self.pos>16777216:
            raise ValueError('JSON')
        self.buf=self.buf[self.pos:]+chunk
        self.pos=0

    def peek(self):
        while True:
            if self.pos>=len(self.buf):
                self.fill()
            if self.buf[self.pos] not in ' \r\n\t':
                return self.buf[self.pos]
            self.pos+=1

    def take(self,ch):
        if self.peek()!=ch:
            raise ValueError('JSON')
        self.pos+=1

    def value(self):
        self.peek()
        while True:
            try:
                v,end=self.decoder.raw_decode(self.buf,self.pos)
                if end<len(self.buf) and self.buf[end] in ':,}] \t\r\n':
                    self.pos=end
                    return v
            except ValueError:
                pass
            self.fill()

    def items(self,bracket):
        end='}' if bracket=='{' else ']'
        self.take(bracket)
        if self.peek()!=end:
            while True:
                if bracket=='{':
                    key=self.value()
                    self.take(':')
                    yield key
                else:
                    yield None
                if self.peek()==end:
                    break
                self.take(',')
        self.take(end)

    def skip(self):
        ch=self.peek()
        if ch in '[{':
            for _ in self.items(ch):
                self.skip()
        else:
            self.value()

    def read(self, section='root'):
        info={}
        for key in self.items('{'):
            if section=='root' and key=='personal_information':
                self.owner=int(self.value().get('user_id') or 0)
            elif section=='root' and key in ('chats','left_chats'):
                yield from self.read('chats')
            elif section=='chats' and key=='list':
                for _ in self.items('['):
                    yield from self.read('dialog')
            elif key in ('name','type','id'):
                info[key]=self.value()
            elif key=='messages' and section!='chats':
                ident=abs(int(info['id']))
                typ=info['type']
                cat={'personal_chat':'person','saved_messages':'saved','bot_chat':'bot',
                     'private_group':'group','private_supergroup':'group','public_supergroup':'group',
                     'private_channel':'channel','public_channel':'channel'}.get(typ)
                if not cat:
                    self.skip()
                    continue
                code=('u' if cat in ('person','saved','bot') else 'g' if typ=='private_group' else 'c')+str(ident)
                meta=(code,cat,label(info.get('name')))
                yield meta,None
                for _ in self.items('['):
                    yield meta,self.value()
            else:
                self.skip()


def desktop(a,meta,v,analyze=False):
    if v.get('type')!='message' or not v.get('date_unixtime'):
        return
    kind={'voice_message':'voice','video_message':'round','video_file':'video',
          'audio_file':'audio','animation':'gif','sticker':'sticker'}.get(v.get('media_type'))
    if not kind:
        kind='photo' if 'photo' in v else 'document' if 'file' in v else 'text' if v.get('text') else 'other'
    if not v.get('from_id') and meta[1]!='saved':
        return
    return event(a,*meta,v['id'],v['date_unixtime'],v.get('from_id')=='user'+str(a) or meta[1]=='saved',
                 kind,v.get('text'),v.get('file_size') or v.get('photo_file_size'),
                 int(v.get('duration_seconds') or 0)*1000,v.get('reply_to_message_id'),
                 v.get('forwarded_from') or v.get('forwarded_from_id'),v.get('edited_unixtime'),analyze)


def history_event(a,meta,msg,analyze=False):
    if type(msg).__name__!='TL_message':
        return
    media=msg.media
    doc=getattr(media,'document',None)
    kind='text' if msg.message else 'other'
    ms=None
    if type(media).__name__=='TL_messageMediaPhoto':
        kind='photo'
    if doc:
        kind='document'
        flags=set()
        for attr in getattr(doc,'attributes',[]):
            typ=type(attr).__name__
            if typ=='TL_documentAttributeAudio':
                flags.add('voice' if attr.voice else 'audio')
            if typ=='TL_documentAttributeVideo':
                flags.add('round' if attr.round_message else 'video')
            if typ=='TL_documentAttributeSticker':
                flags.add('sticker')
            if typ=='TL_documentAttributeAnimated':
                flags.add('gif')
            if getattr(attr,'duration',None):
                ms=int(attr.duration*1000)
        kind=next((k for k in ('sticker','gif','round','voice','audio','video') if k in flags),kind)
    return enrich(event(a,*meta,msg.id,msg.date,msg.out,kind,msg.message,getattr(doc,'size',None),ms,
                 msg.reply_to,msg.fwd_from,msg.edit_date,analyze),msg)


def card_pdf(payload):
    pages=payload.get('pages',[payload])
    if not isinstance(pages,list) or not 1<=len(pages)<=24:
        raise ValueError('pages')
    refs=' '.join(f'{3+i*3} 0 R' for i in range(len(pages)))
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',
             f'<< /Type /Pages /Kids [{refs}] /Count {len(pages)} >>'.encode()]
    size=0
    for page in pages:
        w,h=page['w'],page['h']
        if type(w)!=int or type(h)!=int or (w,h) not in ((1000,970),(1080,1080),(1080,1350),(1080,1920),(1920,1080)):
            raise ValueError('dimensions')
        size+=len(page['jpeg'])
        if size>12000000:
            raise ValueError('report size')
        pic=base64.b64decode(page['jpeg'],validate=True)
        if not pic.startswith(b'\xff\xd8\xff') or not pic.endswith(b'\xff\xd9') or len(pic)>4000000:
            raise ValueError('image')
        stream=f'q {w} 0 0 {h} 0 0 cm /Card Do Q'.encode()
        image=len(objects)+2
        objects.extend([
            f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << /XObject << /Card {image} 0 R >> >> /Contents {image+1} 0 R >>'.encode(),
            f'<< /Type /XObject /Subtype /Image /ColorSpace /DeviceRGB /BitsPerComponent 8 /Width {w} /Height {h} /Filter /DCTDecode /Length {len(pic)} >>\nstream\n'.encode()+pic+b'\nendstream',
            f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'\nendstream'])
    pdf=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets=[]
    for i,body in enumerate(objects,1):
        offsets.append(len(pdf))
        pdf.extend(f'{i} 0 obj\n'.encode()+body+b'\nendobj\n')
    start=len(pdf)
    count=len(objects)+1
    pdf.extend(f'xref\n0 {count}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        pdf.extend(f'{offset:010d} 00000 n \n'.encode())
    pdf.extend(f'trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return pdf


def save_file(st,folder,mode,a,lo,hi,stop,scope=None,private=False,group=None,code=None):
    ext={'backup':'gram','csv':'csv','json':'json','png':'png','pdf':'pdf'}[mode]
    path=os.path.join(folder,'Gram-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.'+ext)
    if mode=='pdf':
        data=card_pdf(a)
        with open(path,'xb') as f:
            f.write(data)
        return path
    if mode=='png':
        data=base64.b64decode(a,validate=True)
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data)>4000000:
            raise ValueError('PNG')
        with open(path,'xb') as f:
            f.write(data)
        return path
    with open(path,'x',encoding='utf-8-sig' if mode=='csv' else 'utf-8',newline='') as f:
        if mode=='backup':
            header=dict(gram=1,settings=st.cfg,legacy=list(st.db.execute('select * from legacy')))
            f.write(json.dumps(header)+'\n')
            for j,row in enumerate(st.db.execute('select m.*,cat,name from msg m join chat using(a,c)')):
                if j%500==0 and stop():
                    raise InterruptedError()
                f.write(json.dumps(row,ensure_ascii=False)+'\n')
            f.write('{"end":true}\n')
        else:
            if code or group or scope in CATEGORIES or st.get('filters:'+str(a)):
                view=Store.__new__(Store)
                view.db=st.db
                view.reader=True
                view.cfg=st.selected_filters(a,group)
                if scope in CATEGORIES:
                    view.cfg['hide']=[k for k in CATEGORIES if k!=scope or k in view.cfg['hide']]
                v=view.report(a,lo,hi,code or '')
            else:
                v=st.report(a,lo,hi)
            if private:
                v=anonymize(st.db,a,v,st.filters(a)['lang'])
                for row in v['rows']:
                    del row['c']
            if mode=='json':
                json.dump(v,f,ensure_ascii=False,indent=2)
            else:
                w=csv.writer(f)
                fields='c cat name s i n m d first last'.split()
                if private:
                    fields.remove('c')
                w.writerow(fields)
                for row in v['rows']:
                    w.writerow(["'"+str(row[k]) if k=='name' and str(row[k]).lstrip().startswith(('=','+','-','@')) else row[k] for k in fields])
    return path


def restore(st,path,stop):
    # Validate in a separate database before merging. Never open an external SQLite file.
    tmp=Store(os.path.join(os.path.dirname(st.db.execute('pragma database_list').fetchone()[2]),'restore-stage.db'))
    try:
        tmp.clear()
        with open(path,encoding='utf-8') as f:
            head=json.loads(f.readline())
            if head['gram']!=1:
                raise ValueError('version')
            cfg=options(head['settings'])
            rows=[]
            for line in f:
                item=json.loads(line)
                if item=={'end':True}:
                    break
                a,c,mid,t,o,k,n,w,b,ms,r,fw,e,cat,name=item
                ev=event(a,c,cat,name,mid,t,o,k,'',b,ms,r,fw,e)
                if not ev or not (0<=int(w)<=int(n)<=10000000):
                    raise ValueError('backup')
                rows.append((*ev[:6],int(n),int(w),*ev[8:]))
                if len(rows)>=1000:
                    if stop():
                        raise InterruptedError()
                    tmp.add(rows,True)
                    rows=[]
            else:
                raise ValueError('incomplete')
            tmp.add(rows,True)

        for d,slot,i,s,p,h in head['legacy']:
            tmp.legacy({'daily':{d:{slot:dict(incoming=i,outgoing=s,attempts=p,hours=json.loads(h))}}})
        if stop():
            raise InterruptedError()
        db=st.db
        db.execute('attach database ? as stage',(tmp.db.execute('pragma database_list').fetchone()[2],))
        try:
            with db:
                if not db.execute('select 1 from chat limit 1').fetchone() and not db.execute("select 1 from kv where k glob 'filters:*'").fetchone():
                    st.cfg=dict(st.cfg,lang=cfg['lang'],theme=cfg['theme'])
                    st.put('settings',st.cfg)
                db.execute('insert or ignore into chat select * from stage.chat')
                db.execute('insert or ignore into msg select * from stage.msg m where not exists(select 1 from main.removed d where d.a=m.a and d.c=m.c and d.id=m.id) and not exists(select 1 from main.filtered_edit e where e.a=m.a and e.c=m.c and e.id=m.id)')
                st.orphans()
                db.execute('replace into legacy select * from stage.legacy')
                st.invalidate()
                # A legacy data merge must never shorten retention for existing accounts.
        finally:
            db.execute('detach database stage')
        st.prune()
    finally:
        tmp.clear()
        tmp.db.close()


def store_metadata(st,a,key,meta,rows,messages):
    # A reply cannot insert or edit a message. Recheck identity after the network wait.
    wanted={r[0]:r[1:] for r in rows}
    updates={}
    for m in messages:
        mid=getattr(m,'id',0)
        if mid not in wanted or type(m).__name__!='TL_message':
            continue
        peer=getattr(m,'peer_id',None)
        field_name={'u':'user_id','c':'channel_id','g':'chat_id'}[meta[0][0]]
        if getattr(peer,field_name,None)!=int(meta[0][1:]):
            continue
        row=history_event(a,meta,m)
        if row and (row[3],row[5],row[4])==wanted[mid] and hasattr(row,'details'):
            updates[mid]=row.details
    changed=0
    with st.db:
        for mid,values in updates.items():
            ident=(a,meta[0],mid)
            if not st.db.execute('select 1 from msg where a=? and c=? and id=? and t=? and k=? and o=?',ident+wanted[mid]).fetchone():
                continue
            old=st.db.execute('select author,sticker,pack,reactions from msg_extra where a=? and c=? and id=?',ident).fetchone() or (None,)*4
            merged=tuple(x if x is not None else y for x,y in zip(old,values))
            if merged!=old:
                st.db.execute('insert or replace into msg_extra values(?,?,?,?,?,?,?)',ident+merged)
                changed+=1
        st.put(key,rows[-1][0])
    return changed


