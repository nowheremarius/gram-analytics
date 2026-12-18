import unittest
from analysis_ext import *


class Invariants(unittest.TestCase):
    def setUp(self):
        self.st = Store(':memory:')
        self.st.reader = True
        self.addCleanup(self.st.db.close)
        self.q = dict(a=1, active=1, page='Diagnostics', verify=True)
        self.now = stamp(date.today())

    def insert(self, channel=True):
        rows = [event(1,'u2','person','Two',i+1,self.now-i,True,'text') for i in range(800)]
        if channel:
            rows += [event(1,'c1','channel','News',i+1,self.now-90000-i,False,'photo') for i in range(200)]
        self.st.add(rows)

    def check(self, displayed, excluded, **changes):
        result = view_snapshot(self.st,dict(self.q,**changes),{})
        self.assertEqual(result['data']['total'],displayed)
        self.assertEqual(result['health']['excluded'],excluded)
        self.assertTrue(result['health']['consistent'])

    def test_empty(self):
        self.check(0,0)

    def test_all_visible(self):
        self.insert(False)
        self.check(800,0)

    def test_old_posts(self):
        self.insert()
        self.check(800,200)
        self.check(200,800,scope='channel')

    def test_fully_excluded(self):
        self.insert()
        self.st.configure_account(1,{'exclude':['c1','u2']})
        self.check(0,1000)

    def test_range(self):
        self.insert()
        self.check(1000,0,lo=str(date.today()-3*DAY))
        self.check(1,999,lo=str(date.today()))
        self.check(0,1000,lo='2020-01-01',hi='2020-01-02')

    def test_accounts(self):
        self.insert()
        self.st.add([event(2,'c1','channel','Other',1,self.now,False,'text')])
        self.check(1,0,a=2,active=2)
        self.check(800,200)

    def test_broken_totals(self):
        self.insert()
        data=view_snapshot(self.st,self.q,{})['data']
        self.assertFalse(totals_match(data,999,200))
        self.assertFalse(totals_match(dict(data,daily={}),1000,200))
        self.assertFalse(totals_match(dict(data,types={}),1000,200))

    def test_simultaneous(self):
        self.st.add([event(1,'u1','person','A',i,self.now,i==1,'text') for i in (1,2)])
        social=view_snapshot(self.st,dict(self.q,c='u1',page='Chats'),{})['extra']['social']['u1']
        self.assertEqual(social['longAt'],self.now)
        self.assertEqual(social['longest'],0)
        self.assertIsNone(symmetric(social['starts']))

    def test_missing_weight(self):
        data=dict(hi=str(date.today()),daily={str(date.today()-15*i*DAY):True for i in range(6)},total=12,sent=6)
        info=dict(starts=[0,0],responses=[None,None])
        result=relationship(data,info,[0,0,1,0,0,0,0])
        self.assertIsNone(result['score'])
        self.assertEqual(relationship(data,info,[0,0,1,0,0,1,0])['score'],100)


class CacheTests(unittest.TestCase):
    def test_budget_and_lru(self):
        cache = ViewCache()
        for i in range(12):
            cache[i] = [date.today(), i]
        cache.get(0)
        cache[12] = []
        self.assertNotIn(1, cache)
        self.assertIn(0, cache)
        cache.limit = 256
        cache[13] = ['x'*500]
        self.assertNotIn(13, cache)
        self.assertLessEqual(sum(cache.sizes.values()), cache.limit)
        cache.clear()
        self.assertFalse(cache.sizes)

    def test_persistent(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'analytics.db')
            st = Store(path)
            st.reader = True
            st.publisher = publisher = sqlite3.connect(path)
            q = dict(page='Overview', a=7, active=7)
            try:
                st.add([event(7, 'u1', 'person', 'Alice', 1, int(time.time()), True, 'text')])
                expected = view_snapshot(st, q, ViewCache())['data']
                self.assertEqual(st.db.execute('select count(*) from summary').fetchone()[0], 1)
                st.db.close()
                st = Store(path)
                st.reader = True
                with patch('analysis_ext.build_buckets', side_effect=AssertionError):
                    self.assertEqual(view_snapshot(st, q, ViewCache())['data'], expected)
                with st.db:
                    st.db.execute("update summary set payload='invalid'")
                self.assertEqual(view_snapshot(st, q, ViewCache())['data'], expected)
                self.assertEqual(view_snapshot(st, dict(q,a=8,active=8), ViewCache())['data']['total'],0)
                st.configure_account(7, dict(exclude=['u1']))
                self.assertEqual(view_snapshot(st, q, ViewCache())['data']['total'],0)
                st.configure_account(7,{})
                st.add([event(7,'u1','person','Alice',2,int(time.time()),False,'text')])
                self.assertEqual(view_snapshot(st,q,ViewCache())['data']['total'],2)
            finally:
                publisher.close()
                st.db.close()

    def test_filtered_report_key(self):
        st = Store(':memory:')
        self.addCleanup(st.db.close)
        st.add([event(1,'u1','person','A',1,int(time.time()),False,'text')])
        self.assertEqual(st.report(1,date.today(),date.today())['total'],1)
        st.cfg=options(dict(exclude=['u1']))
        self.assertEqual(st.report(1,date.today(),date.today())['total'],0)


