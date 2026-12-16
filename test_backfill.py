import tempfile
import unittest
from types import SimpleNamespace as Obj
from imports import *


class BackfillTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=os.path.join(self.tmp.name,'synthetic.db')
        self.st=Store(self.path)
        self.addCleanup(lambda:self.st.db.close())
        self.day=date(2023,1,1)
        self.t=stamp(self.day)
        self.st.add([event(a,'g1','group','Test',mid,self.t,False,'text') for a in (1,2) for mid in range(1,105)],
                    checkpoints={'full:1:g1':[0,110,220],'cursor:1:g1:x':42})

    def page(self):
        return metadata_page(self.st,1,'g1',self.day,self.day,100)

    def message(self,i,chat=1):
        return type('TL_message',(),dict(id=i,peer_id=Obj(chat_id=chat),date=self.t,out=False,
                from_id=Obj(user_id=11),reactions=Obj(results=[]),message='example',media=None,
                reply_to=None,fwd_from=None,edit_date=None))()

    def test_resume_and_scope(self):
        key,meta,rows=self.page()
        self.assertEqual(len(rows),100)
        self.assertEqual(store_metadata(self.st,1,key,meta,rows,[self.message(104),self.message(99,2),self.message(120)]),1)
        self.st.db.close()
        self.st=Store(self.path)
        self.assertEqual([r[0] for r in self.page()[2]],[4,3,2,1])
        self.assertEqual(self.st.get('full:1:g1'),[0,110,220])
        self.assertEqual(self.st.get('cursor:1:g1:x'),42)
        self.assertEqual(self.st.db.execute('select a,id from msg_extra').fetchall(),[(1,104)])
        self.assertEqual(self.st.db.execute('select count(*) from msg').fetchone()[0],208)
        self.st.forget(1,'g1')
        self.assertIsNone(self.st.get(key))
        self.assertEqual(self.st.db.execute('select count(*) from msg').fetchone()[0],104)

    def test_atomic_page(self):
        from unittest.mock import patch
        key,meta,rows=self.page()
        with patch.object(self.st,'put',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                store_metadata(self.st,1,key,meta,rows,[self.message(104)])
        self.assertFalse(self.st.db.execute('select * from msg_extra').fetchall())
        self.assertIsNone(self.st.get(key))
        self.st.remove_messages(1,'g1',[104])
        self.assertEqual(store_metadata(self.st,1,key,meta,rows,[self.message(104)]),0)
        self.st.configure_account(1,dict(exclude=['g1']))
        self.assertRaises(ValueError,self.page)

    def test_legacy_merge_respects_hidden_edit(self):
        path=save_file(self.st,self.tmp.name,'backup',1,self.day,self.day,lambda:False)
        self.st.configure_account(1,dict(skip=['photo']))
        self.st.add([event(1,'g1','group','Test',1,self.t,False,'photo',edit=self.t+42)])
        restore(self.st,path,lambda:False)
        self.assertIsNone(self.st.db.execute('select id from msg where a=1 and id=1').fetchone())


    def test_scoped_export(self):
        self.st.add([event(1,'u8','person','Other',200,self.t,False,'text')])
        for private in [False,True]:
            for fmt in ['csv','json']:
                path=save_file(self.st,self.tmp.name,fmt,1,self.day,self.day,lambda:False,private=private,code='g1')
                with open(path,encoding='utf-8-sig',newline='') as f:
                    rows=json.load(f)['rows'] if fmt=='json' else list(csv.DictReader(f))
                self.assertEqual(len(rows),1)
                self.assertEqual(int(rows[0]['n']),104)
                self.assertEqual('c' in rows[0],not private)
                self.assertNotEqual(rows[0]['name'],'Other')
                if private:
                    self.assertNotIn('Test',rows[0]['name'])

