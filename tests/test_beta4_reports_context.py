import unittest
from analysis_ext import Store, view_snapshot, stamp, date, event


class ReportContext(unittest.TestCase):
    def test_reused_report_cache_keeps_scope_dates_and_account_separate(self):
        st = Store(':memory:')
        self.addCleanup(st.db.close)
        jan = stamp(date(2024, 1, 3))
        feb = stamp(date(2024, 2, 2))
        rows = [event(1,'u11','person','One',1,jan,True,'text'),
                event(1,'u11','person','One',2,feb,True,'text'),
                event(1,'g22','group','Group',1,jan,True,'text'),
                *[event(2,'u11','person','Two',i,jan,True,'text') for i in range(1,4)]]
        st.add(rows)
        cache = {}
        q = dict(active=1,a=1,page='Reports',lo='2024-01-01',hi='2024-01-31')
        def ask(**kw):
            return view_snapshot(st,dict(q,**kw),cache)
        landing=ask()
        self.assertTrue(landing['reportShell'])
        self.assertEqual(landing['data']['total'],0)
        self.assertEqual(landing['reportPeople'],[['u11','One']])
        self.assertEqual(ask(active=2,a=2)['reportPeople'],[['u11','Two']])
        self.assertEqual(ask(reportMode='period')['data']['total'],2)
        self.assertEqual(ask(reportMode='period',scope='person')['data']['total'],1)
        self.assertEqual(ask(reportMode='period',scope='group',lo='2024-02-01',hi='2024-02-29')['data']['total'],0)
        self.assertEqual(ask(reportMode='period',scope='person',lo='2024-02-01',hi='2024-02-29')['data']['total'],1)
        self.assertEqual(ask(active=2,a=2,reportMode='friend',reportPeer='u11')['data']['total'],3)
        self.assertEqual(ask(reportMode='friend',reportPeer='u11')['data']['total'],1)
        self.assertEqual(ask(private=True)['reportPeople'],[])
        with self.assertRaises(ValueError):
            ask(private=True,reportMode='friend',reportPeer='u11')
