from tests import test_core
import unittest
from imports import *
import io

class Extra(unittest.TestCase):
    setUp=test_core.Tests.setUp
    tearDown=test_core.Tests.tearDown

    def test_retention_and_reset(self):
        old=event(7,'u2','person','',7,self.t-100*86400,1,'photo')
        self.st.add([self.row,old])
        self.st.configure({'days':30})
        self.assertEqual(self.st.add([old]),0)
        self.assertEqual(self.st.db.execute('select count(*) from msg').fetchone()[0],1)
        self.st.clear()
        self.assertEqual(self.st.cfg['days'],0)
        self.assertFalse(self.st.db.execute('select * from chat').fetchall())

    def test_truncated_copy(self):
        self.st.add([self.row])
        path=os.path.join(self.dir.name,'broken.gram')
        with open(path,'w') as f:
            f.write('{"gram":1,"settings":{},"legacy":[]}\n')
        with self.assertRaises(ValueError):
            restore(self.st,path,lambda:False)
        self.assertEqual(self.st.report(7,self.d,self.d)['total'],1)

    def test_schema_upgrade(self):
        self.st.add([self.row])
        self.st.db.executescript('drop table summary; drop table legacy; pragma user_version=1;')
        self.st.db.close()
        self.st=Store(self.path)
        self.assertEqual(self.st.db.execute('pragma user_version').fetchone()[0],2)
        self.assertEqual(self.st.report(7,self.d,self.d)['total'],1)

    def test_single_export(self):
        obj=dict(id=68,type='public_supergroup',name='group',messages=[
            dict(id=19,type='message',date_unixtime=str(self.t),from_id='user7',media_type='video_message',file_size=480,duration_seconds=3),
            dict(id=20,type='service')])
        ar=Archive(io.StringIO(json.dumps(obj)),lambda:False)
        self.st.add([desktop(7,m,item) for m,item in ar.read() if item])
        r=self.st.report(7,self.d,self.d,'c68',True)
        self.assertEqual(r['types']['round']['ms'],3000)
        self.assertEqual(r['types']['round']['bs'],480)
        self.assertEqual(r['sent'],1)

    def test_day_boundaries(self):
        begin=stamp(self.d)
        end=stamp(self.d+DAY)
        for i,t in enumerate([begin-1,begin,end-1,end]):
            self.st.add([event(7,'u2','person','',i+1,t,True,'text')])
        stat=self.st.report(7,self.d,self.d)
        self.assertEqual(stat['total'],2)
        self.assertEqual(stat['hours'][0],1)
        self.assertEqual(stat['hours'][23],1)
        self.assertEqual(stat['prev']['total'],1)

