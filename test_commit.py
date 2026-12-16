import unittest
import sqlite3
import time
from core import Store,event

class CommitTest(unittest.TestCase):
    def test_rollback(self):
        st=Store(':memory:')
        self.addCleanup(st.db.close)
        k='full:7:u2'
        with st.db:
            st.put(k,[0,100,200])
            st.db.execute("create trigger fail before insert on msg begin select raise(abort,'test'); end")
        row=event(7,'u2','person','Test',90,int(time.time()),False,'text')
        with self.assertRaises(sqlite3.IntegrityError):
            st.add([row],checkpoints={k:[0,90,200]})
        self.assertEqual(st.get(k),[0,100,200])
        self.assertEqual(st.db.execute('select count(*) from msg').fetchone()[0],0)
        st.db.execute('drop trigger fail')
        self.assertEqual(st.add([row],checkpoints={k:[0,90,200]}),1)
        self.assertEqual(st.get(k),[0,90,200])
        self.assertEqual(st.add([row],checkpoints={k:[200,0,0]}),0)
        self.assertEqual(st.get(k),[200,0,0])
