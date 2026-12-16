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

    def test_selective_checkpoint_and_exclusions(self):
        p=collection(dict(mode='select',cats=['group','channel'],omit=['c3'],extra=False))
        self.st.put('collection:1',p)
        key=position_key(1,'g1','group',p)
        self.assertEqual(self.st.add(self.rows,checkpoints={key:[0,5,8]}),2)
        q=dict(a=1,active=1,page='Overview')
        view=view_snapshot(self.st,q,{})
        self.assertTrue(view['hasCursor'])
        self.assertEqual(view['quality']['state'],'partial')
        self.assertFalse(view['firstSetup'])
        self.st.put('collection:1',collection({}))
        self.assertEqual(self.st.add(self.rows),2)
        self.assertEqual(self.st.get(key),[0,5,8])
        self.assertIsNone(self.st.get('full:1:g1'))

    def test_dates_and_scope(self):
        self.st.add(self.rows)
        q=dict(a=1,active=1,page='Overview')
        cache={}
        for scope,want in [('group','2016-01-01'),('channel','2020-01-01'),('person','2024-02-29')]:
            data=view_snapshot(self.st,dict(q,scope=scope),cache)['data']
            self.assertEqual(data['lo'],want)
        data=view_snapshot(self.st,dict(q,lo='2024-02-01',hi='2024-02-29'),cache)['data']
        self.assertEqual((data['lo'],data['total'],data['days']),('2024-02-01',1,29))

    def test_short_delay_then_resume(self):
        samples=[(i*5,i*100) for i in range(37)]
        self.assertEqual(forecast(samples,180,3600,0,12000,True),(20,600))
        self.assertEqual(forecast(samples,185,3600,0,12000,True)[1],600)
        self.assertIsNone(forecast(samples,185,3600,180,12000,True)[1])
