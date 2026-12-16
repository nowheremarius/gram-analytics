import unittest
from analysis_ext import *


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        self.t=stamp(date(2024,2,29))
        self.q=dict(page='DNA',a=1,active=1)
        self.rows=[event(1,'u2','person','Sample',i+1,self.t+dt,o,'text')
                   for i,(dt,o) in enumerate([(0,1),(10,1),(35,0),(95,1),(3600,0)])]
        self.st.add(self.rows)

    def test_vocabulary(self):
        row=event(1,'u2','person','Sample',10,self.t,True,'text','hello hello https://hidden.example/thanks 97503',analyze=True)
        with self.st.db:
            self.st.put('textOptIn',[1])
        self.assertEqual(self.st.add([row,row]),1)
        data=view_snapshot(self.st,dict(self.q,page='Messages'),{})['lexicon']
        self.assertEqual(data['tokens'],[('hello',2)])
        self.assertEqual(data['samples'],1)
        self.st.clear(1,self.t,self.t+1)
        self.assertEqual(self.st.db.execute('select count(*) from vocabulary').fetchone()[0],0)

    def test_forget(self):
        self.st.add([(2,*self.rows[0][1:])],checkpoints={'full:1:u2':[1,0,0],'full:2:u2':[1,0,0]})
        self.st.forget(1,'u2')
        self.assertEqual(self.st.db.execute('select a from msg').fetchall(),[(2,)])
        self.assertIsNone(self.st.get('full:1:u2'))
        self.assertEqual(self.st.get('full:2:u2'),[1,0,0])
        self.st.forget(2)
        self.assertFalse(self.st.db.execute('select a from msg').fetchall())

    def test_turns(self):
        result=view_snapshot(self.st,dict(self.q,c='u2'),{})
        s=result['extra']['social']['u2']
        self.assertEqual(s['responses'][0]['mean'],25)
        self.assertEqual(s['responses'][1]['median'],60)
        self.assertEqual(s['sessionSpan']['median'],95)
        self.assertEqual(sum(s['sessionDays']),1)
        self.assertEqual(s['responses'][0]['n'],1)
        self.assertEqual(distribution(Counter([1,1,1,2,9]))['p90'],9)
        self.assertIsNone(distribution(Counter()))
        with self.assertRaises(ValueError):
            rules({'breakHours':1,'gap':65})

    def test_hhi(self):
        self.assertEqual(attention([])['hhi'],None)
        self.assertEqual(attention([dict(cat='person',s=1)]*4)['hhi'],0)
        self.assertEqual(attention([dict(cat='person',s=1)])['hhi'],1)

    def test_exclusion(self):
        self.st.configure_account(1,dict(exclude=['u2']))
        row=event(1,'u2','person','Sample',10,self.t,True,'text')
        self.assertEqual(self.st.add([row]),0)
        self.assertEqual(view_snapshot(self.st,self.q,{})['data']['total'],0)
        self.assertEqual(self.st.add([(2,*row[1:])]),1)
        self.st.configure_account(1,dict(exclude=['u2'],collectHidden=True))
        self.assertEqual(self.st.add([row]),1)
        self.assertEqual(view_snapshot(self.st,self.q,{})['data']['total'],0)
        self.st.configure_account(1,{})
        self.assertEqual(view_snapshot(self.st,self.q,{})['data']['total'],6)

    def test_goals(self):
        goal=dict(kind='goals',start='2024-02-29',end='2024-03-01',metric='sent',target=10,title='A')
        save_entry(self.st,1,goal)
        result=view_snapshot(self.st,dict(self.q,page='Goals'),{})
        item=result['journal']['goals'][0]
        self.assertEqual(item['value'],3)
        save_entry(self.st,1,dict(goal,uid=item['uid'],remove=True))
        self.assertEqual(self.st.get('goals:1'),[])
        with self.assertRaises(ValueError):
            save_entry(self.st,1,dict(goal,metric='bad'))
