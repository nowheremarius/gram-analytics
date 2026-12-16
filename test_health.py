import tempfile
import unittest
from health import *


class HealthTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=tmp.name
        self.st=Store(os.path.join(tmp.name,'test.db'))
        self.addCleanup(self.st.db.close)
        self.row=event(7,'u2','person','Private',1,int(time.time()),True,'text','sensitive')
        self.st.add([self.row],checkpoints={'full:7:u2':[0,10,20]})

    def test_quality(self):
        self.assertFalse(valid_cursor([10,8,7]))
        self.assertFalse(valid_cursor([0,True,10]))
        self.assertTrue(valid_cursor([10,0,0]))
        h=diagnostics(self.st,7,True)
        self.assertTrue(h['checked'])
        self.assertEqual(h['quality']['pending'],1)
        self.assertNotIn('Private',json.dumps(h))
        self.assertNotIn('u2',json.dumps(h))
        self.assertEqual(diagnostics(self.st,8)['messages'],0)

    def test_recover(self):
        name=os.path.basename(snapshot(self.st.db,self.folder,lambda:False))
        self.st.clear()
        restore_snapshot(self.st,self.folder,name,lambda:False)
        self.assertEqual(self.st.get('full:7:u2'),[0,10,20])
        self.assertEqual(self.st.db.execute('select count(*) from msg').fetchone()[0],1)
        self.assertEqual(len(snapshots(self.folder)),2)
        with self.assertRaises(ValueError):
            restore_snapshot(self.st,self.folder,'../'+name,lambda:False)
        with self.assertRaises(InterruptedError):
            snapshot(self.st.db,self.folder,lambda:True)
        self.assertFalse(any(n.endswith('partial') for n in os.listdir(self.folder)))


    def test_previous_schema(self):
        path=snapshot(self.st.db,self.folder,lambda:False)
        old=sqlite3.connect(path)
        old.execute('drop table filtered_edit')
        old.close()
        def restore():
            restore_snapshot(self.st,self.folder,os.path.basename(path),lambda:False)
        self.st.clear()
        restore()
        self.assertEqual(self.st.get('full:7:u2'),[0,10,20])
        self.assertEqual(self.st.db.execute('select count(*) from filtered_edit').fetchone(),(0,))
        self.assertEqual(self.st.db.execute('pragma quick_check').fetchone(),('ok',))
        old=sqlite3.connect(path)
        self.assertFalse(old.execute("select 1 from sqlite_master where name='filtered_edit'").fetchone())
        old.execute('create table unexpected(x)')
        old.close()
        with self.assertRaises(ValueError):
            restore()
        self.assertEqual(self.st.db.execute('select count(*) from msg').fetchone(),(1,))



    def test_multi_owner_restore(self):
        old=stamp(date(2019,1,1))
        rows=[event(a,'u2','person','Sample',2,old,False,'text') for a in (7,8)]
        self.st.add(rows,checkpoints={'full:8:u2':[0,30,40]})
        self.st.configure_account(7,dict(days=30))
        self.st.configure_account(8,dict(days=0))
        navigation=dict(order=list(range(22)),hidden=[4],pinned=[2],folded=[])
        self.st.save_navigation(8,navigation)
        name=os.path.basename(snapshot(self.st.db,self.folder,lambda:False))
        self.st.forget(8)
        self.st.configure_account(7,dict(days=90))
        restore_snapshot(self.st,self.folder,name,lambda:False)
        self.st.prune()
        self.assertEqual(self.st.filters(7)['days'],30)
        self.assertEqual(self.st.filters(8)['days'],0)
        self.assertEqual(self.st.get('navigation:8'),navigation)
        self.assertIsNone(self.st.get('navigation:7'))
        self.assertEqual(self.st.get('full:7:u2'),[0,10,20])
        self.assertEqual(self.st.get('full:8:u2'),[0,30,40])
        self.assertEqual(self.st.db.execute('select a,id from msg order by a').fetchall(),[(7,1),(8,2)])

