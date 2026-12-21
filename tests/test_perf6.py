"""Cache and WAL regressions with no SDK or network."""
import os,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from analysis_ext import *
from achievements import achievement_rows,achievement_score


class Perf6(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=os.path.join(tmp.name,'fixture.db')
        self.st=Store(self.path)
        self.st.reader=True
        self.st.publisher=sqlite3.connect(self.path,timeout=.01)
        self.addCleanup(self.st.db.close)
        self.addCleanup(self.st.publisher.close)
        self.t=stamp(date.today()-300*DAY)
        self.st.add([self.row(i) for i in range(1,151)]+[self.row(1,8)])
        self.cache=ViewCache()

    def row(self,i,a=7,**kw):
        return event(a,'u1','person','Test',i,self.t+3600*i,True,'text','hi',**kw)

    def read(self,page='Goals',a=7,**kw):
        return view_snapshot(self.st,dict(a=a,active=a,page=page,**kw),self.cache)

    def equal_full(self):
        actual=self.read()['journal']['achievements']['items']
        reference=achievement_score(achievement_rows(self.st,7,self.st.filters(7)))
        self.assertEqual(actual,reference)
        return actual

    def test_append_resume(self):
        self.equal_full()
        self.st.add([self.row(151)])
        with patch('achievements.achievement_rows',wraps=achievement_rows) as calls:
            self.assertEqual(self.equal_full()[0]['value'],151)
            self.assertEqual(calls.call_args.args[3],self.t+150*3600+1)

    def test_edit_delete_reimport(self):
        self.equal_full()
        self.st.add([event(7,'u1','person','Test',22,self.t+22*3600,False,'photo',edit=True)])
        self.assertEqual(self.equal_full()[0]['value'],149)
        self.st.remove_messages(7,'u1',[30])
        self.assertEqual(self.equal_full()[0]['value'],148)
        self.assertEqual(self.st.add([self.row(30),self.row(31)]),0)
        self.equal_full()

    def test_same_second_and_backfill(self):
        self.equal_full()
        for i,k in [(151,150),(152,5)]:
            self.st.add([event(7,'u1','person','Test',i,self.t+k*3600,True,'voice',ms=1234)])
            self.equal_full()

    def test_filter_and_account(self):
        self.equal_full()
        self.st.configure_account(7,{'exclude':['u1']})
        self.assertFalse(self.equal_full()[0]['value'])
        self.assertEqual(self.read(a=8)['journal']['achievements']['items'][0]['value'],1)
        self.assertFalse(self.read(private=True)['journal']['achievements'])

    def test_appearance_does_not_invalidate(self):
        self.equal_full()
        self.st.configure_account(7,{'theme':'light','lang':'en'})
        with patch('achievements.achievement_score',side_effect=AssertionError),patch('analysis_ext.build_buckets',side_effect=AssertionError):
            self.assertEqual(self.read()['cfg']['theme'],'light')

    def test_abort_does_not_publish(self):
        self.st.db.set_progress_handler(lambda:1,20)
        with self.assertRaises(sqlite3.OperationalError):
            self.read()
        self.st.db.set_progress_handler(None,0)
        self.assertEqual(self.equal_full()[0]['value'],150)

    def test_stale_wal_reader(self):
        db=self.st.db
        db.execute('begin')
        db.execute('select count(*) from msg').fetchone()
        other=Store(self.path)
        try:
            other.add([self.row(151)])
            write_piece(self.st,7,'late','token',[1])
        finally:
            other.db.close()
            db.rollback()
        self.assertIsNone(read_piece(self.st,7,'late','token'))
        self.equal_full()

    def test_interrupted_publication(self):
        self.equal_full()
        self.st.publisher.execute('begin immediate')
        self.st.publisher.execute('delete from summary')
        self.st.publisher.rollback()
        self.st.achievement_token=None
        self.equal_full()
        self.assertEqual(self.st.db.execute('pragma integrity_check').fetchone()[0],'ok')

    def test_fast_health(self):
        self.st.defer_count=True
        sql=[]
        self.st.db.set_trace_callback(sql.append)
        h=self.read('Diagnostics')['health']
        self.assertIsNone(h['checked'])
        self.assertIsNone(h['messages'])
        self.assertFalse(any('count(*) from msg' in s or 'quick_check' in s for s in sql))
        check=self.read('Diagnostics',verify=True)['health']
        self.assertTrue(check['consistent'])
        self.assertEqual(self.read('Diagnostics')['health']['previous']['checkedAt'],check['checkedAt'])

    def test_interrupted_cache_upgrade(self):
        with self.st.db:
            self.st.put('appearance:7',{'density':'dense'})
            self.st.db.execute("insert into summary values('fast6:7:score:10','damaged')")
        self.equal_full()
        self.assertEqual(self.st.get('appearance:7')['density'],'dense')
        self.assertEqual(self.st.db.execute('pragma user_version').fetchone()[0],2)

    def test_manual_goals_share_daily(self):
        with self.st.db:
            self.st.put('goals:7',[dict(start=str(date.today()-301*DAY),end=str(date.today()),metric='sent',target=1)])
        self.assertEqual(self.read()['journal']['goals'][0]['value'],150)

    def test_silence_boundary(self):
        with self.st.db:self.st.put('complete:7',int(time.time()))
        self.read()
        self.st.add([event(7,'u1','person','Test',151,self.t+8*86400,True,'text')])
        self.assertEqual(self.read()['journal']['achievements']['items'],
            achievement_score(achievement_rows(self.st,7,self.st.filters(7)),self.st.get('complete:7')))


    def test_restored_media_and_timeline(self):
        for page in ('Overview','Media','Timeline'):
            self.read(page)
        self.cache=ViewCache()
        with patch('analysis_ext.build_buckets',side_effect=AssertionError),patch('analysis_ext.extended_report',side_effect=AssertionError):
            self.read('Overview')
            self.read('Media')
            self.assertTrue(self.read('Timeline')['extra']['ranks'])
