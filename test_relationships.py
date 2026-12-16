import tempfile,unittest
from analysis_ext import *


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.st=Store(os.path.join(self.temp.name,'stats.db'))
        self.lo=date(2023,1,1)
        self.hi=date(2023,4,30)
        t=stamp(self.lo)
        items=[(0,1),(1800,0),(3600,1),(3600+28800,0),(86400,1),(86400*45,0)]
        self.st.add([event(7,'u2','person','Alex',i+1,t+offset,out,'voice',ms=9000) for i,(offset,out) in enumerate(items)])
        self.st.add([event(7,'u3','person','Jo',1,t+27000,False,'text'),event(7,'c2','channel','News',1,t,True,'text'),
                     event(8,'u2','person','Alex',1,t,False,'voice',ms=1000)])

    def tearDown(self):
        self.st.db.close()
        self.temp.cleanup()

    def test_metrics_and_read_only(self):
        st=self.st
        before=st.db.total_changes
        st.db.execute('pragma query_only=ON')
        data=extended_report(st,{},7,self.lo,self.hi,'','Relationships')['social']
        self.assertEqual(st.db.total_changes,before)
        self.assertEqual(set(data),{'u2','u3'})
        v=data['u2']
        self.assertEqual(v['starts'],[2,1])
        self.assertEqual(v['voices'],[27000,27000])
        self.assertEqual((v['streak'],v['record'],v['night']),(2,4,5))
        self.assertEqual((v['sessions'],v['duration'],v['most'],v['longest']),(1,3600,3,3600))
        self.assertEqual((v['returns'],v['pause'],v['silent']),(1,44,74))
        self.assertEqual(v['months'],{'2023-01':[2,3],'2023-02':[1,0]})
        self.assertEqual(data['u3']['sessions'],0)

    def test_ranking_and_filters(self):
        ranks=extended_report(self.st,{},7,self.lo,self.hi,'','Race')['ranks']
        self.assertEqual(ranks['2023-01'],[['u2',5,3],['u3',1,0]])
        self.st.configure({'exclude':['u2']})
        self.assertEqual(extended_report(self.st,{},7,self.lo,self.hi,'','Race')['ranks'],{'2023-01':[['u3',1,0]]})
        self.st.configure({'skip':['voice']})
        self.assertEqual(set(extended_report(self.st,{},7,self.lo,self.hi,'','Relationships')['social']),{'u3'})

    def test_progress(self):
        d={'2023-01-03':[905,0],'2023-01-01':[99,9000],'2023-01-02':[1,20]}
        self.assertEqual(milestones(d),[[1,'2023-01-01'],[100,'2023-01-02'],[1000,'2023-01-03']])
        self.assertEqual(milestones({}),[])
