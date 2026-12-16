import unittest
from analysis_ext import *
from types import SimpleNamespace as Obj
from imports import history_event


class DetailTests(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.t=stamp(date(2021,1,1))
        self.q=dict(page='Messages',active=1,a=1)
        self.cache={}

    def row(self,a=1,mid=1,count=4,out=True,kind='text',edit=0):
        row=event(a,'g1','group','Group',mid,self.t+mid,out,kind,edit=edit)
        return enrich(row,dict(from_id=123,reactions=dict(results=[dict(reaction=dict(emoticon='🔥'),count=count,chosen_order=0)])))

    def read(self,**kw):
        return view_snapshot(self.st,dict(self.q,**kw),self.cache)['details']

    def test_scopes_and_updates(self):
        self.st.add([self.row(),self.row(),self.row(2,count=9),self.row(mid=2,out=False,count=2)])
        d=self.read()
        self.assertEqual((d['total'],d['sent'],d['received'],d['authors']),(6,2,3,2))
        self.assertEqual(d['participants'],[('123',2)])
        self.assertIsNone(self.read(private=True))
        self.assertIsNone(self.read(scope='person'))
        self.assertIsNone(self.read(lo='2021-01-02'))
        self.st.add([self.row(count=7)])
        self.assertEqual(self.read()['total'],9)
        self.st.remove_messages(1,'g1',[1])
        self.assertEqual(self.read()['total'],2)
        self.st.forget(1)
        self.assertEqual(self.read(a=2,active=2)['total'],9)
        self.assertEqual(self.st.db.execute('select a from msg_extra').fetchall(),[(2,)])

    def test_sticker_and_coverage(self):
        att=type('TL_documentAttributeSticker',(),{'stickerset':Obj(id=77)})()
        msg=type('TL_message',(),dict(id=1,date=self.t,out=False,message='',media=Obj(document=Obj(id=99,attributes=[att])),
             reply_to=None,fwd_from=None,edit_date=None,from_id=Obj(user_id=56),
             reactions=Obj(min=True,results=[Obj(reaction=Obj(document_id=987),count=5)])))()
        self.st.add([history_event(1,('g1','group','G'),msg)])
        d=self.read()
        self.assertEqual(d['packs'],[('77',1)])
        self.assertEqual(d['stickers'],[('99',1)])
        self.assertEqual(d['reactions'],[('custom:987',5)])
        self.assertEqual(d['chosenSamples'],0)
        self.st.add([self.row(edit=self.t+10)])
        self.assertEqual(self.read()['packs'],[])
        self.st.configure_account(1,dict(days=30))
        self.assertFalse(self.st.db.execute('select * from msg_extra').fetchall())


    def test_history_prefix(self):
        with self.st.db:
            self.st.put('model:1',dict(enabled=True))
        events=[event(1,'u2','person','Test',i+1,self.t+i*86400,i%2,'text') for i in range(84)]
        self.st.add(events)
        def model(hi):
            return view_snapshot(self.st,dict(self.q,c='u2',lo='2021-01-01',hi=hi),self.cache)['model']
        result=model('2021-05-10')
        self.assertEqual([x['date'] for x in result['history']],['2021-03-31','2021-04-30','2021-05-10'])
        for point in result['history']:
            prefix=model(point['date'])['result']
            self.assertEqual(prefix['score'],point['score'])
            self.assertEqual(prefix['values'],point['values'])
        self.st.add([event(1,'u2','person','Test',111,self.t+112*86400,True,'text')])
        self.assertEqual(result['history'][0],model('2021-05-10')['history'][0])
        with self.st.db:
            self.st.put('model:1',dict(enabled=False))
        self.assertNotIn('history',model('2021-05-10'))



    def test_templates(self):
        self.st.add([self.row()])
        spec=dict(name='Trial',blocks=['top','balance'],ratio='9:16',tone='paper',format='pdf')
        self.st.save_template(1,dict(spec,contacts=['g1']))
        self.st.save_template(2,spec)
        for bad in (dict(blocks=['top']*2),dict(name=''),dict(ratio='1:0'),dict(blocks=['unknown'])):
            with self.assertRaises(ValueError):
                self.st.save_template(1,dict(spec,**bad))
        q=dict(self.q,page='Reports')
        self.assertEqual(view_snapshot(self.st,q,{})['templates'],[spec])
        self.assertFalse(view_snapshot(self.st,dict(q,private=True),{})['templates'])
        self.st.save_template(1,dict(spec,remove=True))
        self.assertFalse(self.st.get('templates:1'))
        self.st.save_template(1,spec)
        self.st.forget(1)
        self.assertFalse(self.st.get('templates:1'))
        self.assertEqual(self.st.get('templates:2'),[spec])



    def test_dictionary_months(self):
        with self.st.db:
            self.st.put('textOptIn',[1])
        self.st.add([event(1,'g1','group','A',1,self.t,True,'text','🔥🔥 hello',analyze=True),
                     event(1,'g1','group','A',2,self.t+32*86400,True,'text','😊',analyze=True),
                     event(1,'g1','group','A',3,self.t+32*86400,True,'voice',ms=1000,analyze=True),
                     event(1,'g2','group','B',4,self.t,True,'text','😂',analyze=True)])
        q=dict(self.q,c='g1')
        d=view_snapshot(self.st,q,{})
        self.assertEqual([(x['month'],x['n'],x['samples']) for x in d['lexicon']['emoji']],
                         [('2021-01',2,1),('2021-02',1,2)])
        self.assertEqual(view_snapshot(self.st,dict(q,private=True),{})['lexicon'],dict(enabled=False))
        self.assertEqual(d['data']['types']['voice']['timed'],1)
        self.st.configure_account(1,dict(skip=['voice']))
        self.assertEqual(view_snapshot(self.st,q,{})['lexicon']['samples'],2)



    def test_removal_stale_and_recovery(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            self.st.add([self.row(edit=self.t+50,count=10)])
            self.st.add([self.row(edit=self.t+20,count=7),self.row(count=1)])
            self.assertEqual(self.read()['total'],10)
            saved=os.path.basename(snapshot(self.st.db,folder,lambda:False))
            self.st.clear(1,self.t,self.t+100)
            self.assertFalse(self.st.db.execute('select * from msg_extra').fetchall())
            restore_snapshot(self.st,folder,saved,lambda:False)
            self.assertEqual(self.read()['total'],10)
            self.st.configure_account(1,dict(skip=['photo']))
            self.st.add([self.row(kind='photo',edit=self.t+60)])
            self.assertFalse(self.st.db.execute('select * from msg_extra').fetchall())

    def test_minimal_and_untrusted(self):
        row=event(1,'g1','group','Synthetic',1,self.t,False,'text')
        self.st.add([enrich(row,dict(from_id=-2,reactions=dict(results=[
            dict(reaction=dict(emoticon='private sequence'),count=5)])))])
        value=self.read()
        self.assertEqual(value['reactions'],[('other',5)])
        self.assertEqual(value['members'],0)
        self.st.add([enrich(row,dict(reactions=dict(results=[])))])
        self.assertEqual(self.read()['total'],0)
        self.st.add([enrich(row,dict(reactions=dict(reactions_as_tags=True,results=[
            dict(reaction=dict(emoticon='🔥'),count=7)])))])
        self.assertEqual(self.read()['total'],0)



    def test_batch_versions(self):
        self.st.add([self.row(mid=i) for i in range(1,101)])
        self.assertEqual(self.read()['total'],400)
        self.st.remove_messages(1,'g1',[1])
        self.st.add([self.row(mid=1),self.row(mid=101)])
        self.assertEqual(self.read()['total'],400)
        self.assertEqual(self.st.db.execute('select count(*) from msg_extra').fetchone(),(100,))
        self.assertFalse(self.st.db.execute('select 1 from msg_extra where id=1').fetchone())



    def test_rank_and_filter(self):
        rows=[]
        for i,user in enumerate((61,52,61,73,52,61),1):
            rows.append(enrich(event(1,'g1','group','A',i,self.t+i,False,'text'),{'from_id':user}))
        self.st.add(rows)
        self.assertEqual(self.read()['participants'],[('61',3),('52',2),('73',1)])
        self.st.configure_account(1,dict(exclude=['g1']))
        self.assertIsNone(self.read())

