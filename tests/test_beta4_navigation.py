import unittest
from analysis_ext import Store, view_snapshot, stamp, date, event
from details import enrich


class Beta4Navigation(unittest.TestCase):
    def setUp(self):
        self.st = Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.query = dict(active=1, a=1, page='Messages')

    def test_save_without_renumbering_and_validate_legacy(self):
        old = dict(order=list(range(22)), hidden=[2], pinned=[7,3], folded=[0])
        self.st.save_navigation(1, old)
        new = dict(old, order=[i for i in old['order'] if i != 2], hidden=[])
        self.st.save_navigation(1, new)
        self.assertEqual(self.st.get('navigation:1'), new)
        with self.assertRaises(ValueError):
            self.st.save_navigation(1, dict(new,order=[i for i in range(22) if i != 8]))

    def test_archive_local_account_and_private(self):
        self.st.put('archiveCodes:1',['u123'])
        self.st.put('archiveCodes:2',['u456'])
        self.assertEqual(view_snapshot(self.st,self.query,{})['archived'], ['u123'])
        self.assertEqual(view_snapshot(self.st,dict(self.query,a=2,active=2),{})['archived'], ['u456'])
        self.assertIsNone(view_snapshot(self.st,dict(self.query,private=True),{})['archived'])

    def test_visible_authors_without_reaction_aggregation(self):
        row = event(1,'g1','group','Group',1,stamp(date(2023,1,1)),True,'text')
        row = enrich(row,dict(from_id=123,reactions=dict(results=[dict(reaction=dict(emoticon='👍'),count=4,chosen_order=0)])))
        self.st.add([row])
        cache = {}
        old = view_snapshot(self.st,self.query,cache)['details']
        new = view_snapshot(self.st,dict(self.query,authorsOnly=True),cache)['details']
        self.assertEqual(old['total'],4)
        self.assertEqual(new['total'],0)
        self.assertEqual(old['participants'],new['participants'])
        self.assertEqual(view_snapshot(self.st,self.query,cache)['details']['total'],4)
