import unittest
from analysis_ext import *


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.cache={}
        self.q=dict(page='Overview',a=1,active=1)
        self.base=stamp(date(2024,2,29))
        self.rows=[event(1,'u'+str(i),'person','Contact',i,self.base,1,'text','abc') for i in [3,4]]
        self.st.add(self.rows)

    def result(self,**params):
        return view_snapshot(self.st,dict(self.q,**params),self.cache)['data']

    def test_isolation_and_invalidation(self):
        self.assertEqual(self.result()['total'],2)
        original=self.st.fragments['u4']
        self.st.add([event(1,'u3','person','Contact',5,self.base-86400,0,'photo')])
        stats=self.result()
        self.assertIs(self.st.fragments['u4'],original)
        self.assertEqual((stats['total'],stats['years']['2024'],sum(stats['weeks'].values())),(3,3,3))
        self.assertEqual(self.result(fresh=True),stats)
        self.st.add(self.rows)
        self.assertEqual(self.result(),stats)
        self.assertEqual(self.result(a=2,active=2)['total'],0)
        self.st.clear(1,self.base,self.base+1)
        self.assertEqual(self.result()['total'],1)
        self.st.clear()
        self.assertEqual(self.result()['total'],0)

    def test_upgrade_v2(self):
        db=self.st.db
        db.execute('drop table revision')
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            path=os.path.join(folder,'old.db')
            with db:
                self.st.put('full:1:u3',[0,10,20])
            dst=sqlite3.connect(path)
            db.backup(dst)
            dst.close()
            new=Store(path)
            try:
                self.assertEqual(view_snapshot(new,self.q,{})['data']['total'],2)
                self.assertEqual(new.get('full:1:u3'),[0,10,20])
                self.assertEqual(new.db.execute('pragma quick_check').fetchone()[0],'ok')
            finally:
                new.db.close()
