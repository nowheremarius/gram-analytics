import unittest
from analysis_ext import *


class Beta4Graphs(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)

    def record(self, a, chat, mid, raw, sent=True, kind='text', size=0):
        self.st.add([event(a,chat,'person',chat,mid,stamp(date.fromisoformat(raw))+3600,sent,kind, size)])

    def test_milestone_continuation(self):
        self.assertEqual(next_milestone(0),1)
        self.assertEqual(next_milestone(100000),250000)
        self.assertEqual(next_milestone(10000000),20000000)
        self.assertEqual(next_milestone(20000000),50000000)
        self.assertEqual(milestones({'2020-01-01':[20000000,0]})[-1],[20000000,'2020-01-01'])

    def test_anniversaries_leap_year_and_account_isolation(self):
        self.record(1,'u1',1,'2020-02-29')
        self.record(1,'u2',1,'2025-01-01')
        self.record(2,'u3',1,'2021-02-28')
        cfg=options({})
        matches=upcoming_anniversaries(self.st.db,1,cfg,date(2025,12,31))
        self.assertEqual([(x['c'],x['next'],x['days']) for x in matches],
                         [('u2','2026-01-01',1),('u1','2026-02-28',59)])
        self.assertEqual(upcoming_anniversaries(self.st.db,1,cfg,date(2028,2,29))[0]['next'],'2028-02-29')
        self.assertEqual(upcoming_anniversaries(self.st.db,1,options({'exclude':['u1']}),date(2025,12,31))[0]['c'],'u2')

    def test_ranks_local_week_and_directions(self):
        self.record(1,'u1',1,'2025-12-29',True,'voice')
        self.record(1,'u1',2,'2026-01-04',False,'photo')
        self.record(1,'u1',3,'2026-01-05',True)
        self.record(2,'u1',4,'2025-12-29',False,'voice')
        actual=race_ranks(self.st.db,' from msg m join chat using(a,c) where m.a=?',[1])
        self.assertEqual(actual['week']['2025-12-29'],[['u1',2,1,1,0,1,2]])
        self.assertEqual(actual['week']['2026-01-05'],[['u1',1,1,0,0,0,0]])
        self.assertEqual(actual['year']['2026'],[['u1',2,1,1,0,0,1]])
        self.assertEqual(actual['month']['2025-12'],[['u1',1,1,0,0,1,1]])
