import io
import unittest
import tempfile
from imports import *


class Tests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.path=os.path.join(self.dir.name,'gram.db')
        self.st=Store(self.path)
        self.d=date.today()-DAY
        self.t=stamp(self.d)+3600
        self.row=event(7,'u2','person','+1 222 333 4444',1,self.t,True,'text','private content')

    def tearDown(self):
        self.st.db.close()
        self.dir.cleanup()

    def test_duplicates(self):
        self.assertEqual(self.st.add([self.row]*3),1)
        self.st.db.close()
        self.st=Store(self.path)
        self.assertEqual(self.st.add([self.row]),0)
        self.assertEqual(self.st.add([(8,*self.row[1:]),(7,'u3',*self.row[2:])]),2)
        r=self.st.report(7,self.d,self.d)
        self.assertEqual((r['total'],r['words'],r['chars']),(2,4,30))
        self.assertEqual(r['rows'][0]['name'],'u2')
        self.assertNotIn('private content',str(list(self.st.db.iterdump())))
        self.assertEqual(self.st.report(8,self.d,self.d)['total'],1)
        self.assertIsNone(event(7,'u2','person','',-1,self.t,1,'text'))

    def test_filters(self):
        self.st.add([self.row,event(7,'c3','group','',2,self.t+86400,False,'voice',size=100,ms=2000)])
        r=self.st.report(7,self.d,self.d+DAY)
        self.assertEqual(r['streak'],2)
        self.assertEqual(self.st.report(7,self.d+DAY,self.d+DAY)['prev']['sent'],1)
        self.st.configure(dict(hide=['group']))
        self.assertEqual(self.st.report(7,self.d,self.d+DAY)['total'],1)
        self.st.configure({})
        self.st.clear(7,stamp(self.d),stamp(self.d+DAY))
        self.assertEqual(self.st.report(7,self.d,self.d+DAY)['types']['voice']['ms'],2000)

    def test_stream(self):
        v=dict(id=1,type='message',from_id='user7',date_unixtime=str(self.t),text=['a',{'text':'b'*68000}])
        chat=dict(id=2,type='personal_chat',name='x',messages=[v,v])
        blob=json.dumps(dict(personal_information=dict(user_id=7),chats=dict(list=[chat])))
        ar=Archive(io.StringIO(blob),lambda:False)
        rows=[desktop(7,m,item) for m,item in ar.read() if item]
        self.assertEqual(ar.owner,7)
        self.assertEqual(rows[0][6],68001)
        self.assertEqual(self.st.add(rows+[self.row]),1)
        with self.assertRaises(InterruptedError):
            list(Archive(io.StringIO(blob),lambda:True).read())

    def test_backup(self):
        self.st.configure(dict(lang='en'))
        self.st.add([self.row])
        self.st.legacy(dict(daily={str(self.d):{'0':dict(incoming=1,outgoing=2,attempts=8,hours=[0]*24)}}))
        p=save_file(self.st,self.dir.name,'backup',7,self.d,self.d,lambda:False)
        self.st.clear()
        restore(self.st,p,lambda:False)
        self.assertEqual(self.st.cfg['lang'],'en')
        self.assertEqual(self.st.report(7,self.d,self.d)['total'],1)
        self.assertEqual(self.st.db.execute('select attempts from legacy').fetchone()[0],8)
        for k in ('csv','json'):
            with open(save_file(self.st,self.dir.name,k,7,self.d,self.d,lambda:False),encoding='utf-8-sig') as f:
                self.assertNotIn('private content',f.read())

if __name__=='__main__':
    unittest.main()
