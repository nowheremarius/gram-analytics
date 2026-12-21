import unittest
from analysis_ext import *


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.lo=date(2023,1,1)
        self.hi=date(2023,3,3)
        rows=[]
        for i in range(1200):
            j=i%5
            rows.append(event(1,['u3','g1','c3','u2','u1'][j],CATEGORIES[j],'x',i+1,stamp(self.lo)+i*3600,i%3!=0,KINDS[i%len(KINDS)],'Hi world',25,1500,True,False,True))
        self.st.add(rows)

    def test_scopes(self):
        cfg=options({'skip':['sticker'],'exclude':['u2']})
        blocks,_=build_buckets(self.st,1,self.lo,self.hi,cfg)
        self.st.reader=True
        for scope in ('',*CATEGORIES):
            self.st.cfg=dict(cfg,hide=[k for k in CATEGORIES if scope and k!=scope])
            for media in [True,False]:
                actual=merge_buckets(blocks,self.lo,self.hi,scope,media)
                expected=self.st.report(1,self.lo,self.hi,media=media,compare=False)
                for key in expected:
                    self.assertEqual(actual[key],expected[key],(key,scope,media))

    def test_milestones(self):
        self.st.reader=True
        cache={}
        q=dict(page='Records',scope='',a=1,active=1,hi=str(self.hi))
        out=view_snapshot(self.st,q,cache)
        goals=out['extra']['milestones']
        self.assertEqual([x[0] for x in goals],[1,100])
        for n,d,c,mid,name,t,k in goals:
            hit=self.st.db.execute('select c,id from msg where o=1 order by t,id,c limit 1 offset ?',(n-1,)).fetchone()
            self.assertEqual((c,mid),hit)
        group=view_snapshot(self.st,dict(q,scope='group'),cache)
        self.assertEqual(set(x[2] for x in group['extra']['milestones']),{'g1'})
        self.assertEqual(group['extra']['social'],{})
        self.assertEqual(view_snapshot(self.st,dict(q,active=2,a=2),cache)['data']['total'],0)

    def test_observations_private_activity_forecast(self):
        self.st.reader=True
        q=dict(page='Insights',scope='',a=1,active=1,lo=str(self.lo),hi=str(self.hi))
        out=view_snapshot(self.st,q,{})
        self.assertTrue(out['extra']['social'])
        self.assertEqual(len(out['extra']['factWindows']),2)
        self.assertGreater(out['extra']['factWindows'][0]['messages'],0)
        peer=dict(q,page='Chats',c='u3')
        regular=view_snapshot(self.st,peer,{})
        self.assertNotIn('activityForecast',regular['model'])
        self.assertIn('textLengths',regular['extra'])
        forecast=view_snapshot(self.st,dict(peer,factForecast=True),{})
        self.assertEqual([v['days'] for v in forecast['model']['activityForecast']['windows']],[7,30])
