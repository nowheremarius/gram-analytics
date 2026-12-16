import unittest
from analysis_ext import *


class CollectionTest(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.rows=[event(1,c,k,'Test',i+1,stamp(day),out,'text') for i,(c,k,day,out) in enumerate([
            ('g1','group',date(2016,1,1),False),('u1','person',date(2024,2,29),False),
            ('g1','group',date(2024,3,1),True),('c3','channel',date(2020,1,1),False)])]

    def test_dates(self):
        self.st.add(self.rows)
        q=dict(a=1,active=1,page='Overview')
        cache={}
        for scope,code,want in [('','','2016-01-01'),('person','','2024-02-29'),('','c3','2020-01-01')]:
            data=view_snapshot(self.st,dict(q,scope=scope,c=code),cache)['data']
            self.assertEqual(data['lo'],want)
        self.st.put('collection:1',collection(dict(mode='personal')))
        self.assertEqual(view_snapshot(self.st,q,cache)['data']['total'],4)

    def test_policy(self):
        p=collection(dict(mode='personal'))
        self.st.put('collection:1',p)
        self.assertEqual(self.st.add(self.rows),2)
        self.assertEqual(self.st.add(self.rows),0)
        self.assertEqual(self.st.add([(2,*r[1:]) for r in self.rows]),4)
        self.assertNotEqual(position_key(1,'g1','group',p),'full:1:g1')
        self.assertEqual(position_key(1,'u1','person',p),'full:1:u1')
        self.st.put('collection:1',collection({}))
        self.assertEqual(self.st.add(self.rows),2)

    def test_range(self):
        p=collection(dict(mode='select',depth='range',lo='2024-02-29',hi='2024-02-29',include=['u1','g1'],omit=['g1']))
        self.assertEqual(list(filter(None,(collected(p,r,True) for r in self.rows))),[self.rows[1]])
        self.assertFalse(collected(collection(dict(depth='new')),self.rows[0],True))
        self.assertTrue(collected(collection(dict(depth='new')),self.rows[0]))
        with self.assertRaises(ValueError):
            collection(dict(mode='select',include=['*']))

    def test_rate(self):
        s=[(i*5,i*100) for i in range(10)]
        self.assertEqual(forecast(s,45,900,0,1200,True),(20,60))
        for now,resume,ready in [(90,0,True),(45,42,True),(45,0,False)]:
            self.assertIsNone(forecast(s,now,900,resume,1200,ready)[1])
