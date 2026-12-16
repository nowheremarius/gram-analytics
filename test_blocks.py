import tempfile,unittest
from analysis_ext import *


class BlockTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=os.path.join(tmp.name,'blocks.db')
        self.st=Store(self.path)
        self.addCleanup(lambda:self.st.db.close())
        self.base=stamp(date(2020,1,1))
        self.q=dict(page='Overview',a=1,active=1)
        self.cache={}

    def row(self,i,a=1,t=None,edit=0,n=2):
        return (a,'g1',i,t or self.base+i,i%2,KINDS[i%7],n,1,None,None,0,0,edit,'group','G')

    def read(self):
        return view_snapshot(self.st,self.q,self.cache)['data']

    def test_isolation(self):
        self.st.add([self.row(1),self.row(1,2)],checkpoints={'full:2:g1':[0,2,4]})
        self.st.configure_account(1,dict(days=30,pause=True,theme='light',lang='en'))
        self.assertEqual(self.st.filters(2),options({}))
        self.assertEqual(list(self.st.db.execute('select a from msg')),[(2,)])
        self.assertEqual(self.st.add([self.row(2),self.row(2,2)]),1)
        self.st.forget(1)
        self.assertEqual(self.st.get('full:2:g1'),[0,2,4])
        self.assertEqual(view_snapshot(self.st,dict(self.q,a=2),{})['data']['total'],2)

    def test_replay_edit_delete(self):
        self.st.add([self.row(1),self.row(1,2)])
        self.read()
        rev=lambda:self.st.db.execute('select v from revision where a=1').fetchone()[0]
        before=rev()
        self.st.add([self.row(1)],checkpoints={'full:1:g1':[1,0,0]})
        self.assertEqual(rev(),before)
        self.assertEqual(self.st.get('full:1:g1'),[1,0,0])
        self.st.add([self.row(1,edit=1,n=42)])
        self.assertEqual(self.read()['edit'],1)
        self.assertEqual(self.read()['chars'],42)
        self.st.add([self.row(1),self.row(1,edit=1,n=42)])
        self.assertEqual(rev(),before+1)
        self.assertEqual(self.st.remove_messages(1,'g1',[1,1]),1)
        self.assertEqual(self.st.remove_messages(1,'g1',[1]),0)
        self.assertEqual(self.st.add([self.row(1)]),0)
        self.assertEqual(self.read()['total'],0)
        self.assertEqual(self.st.db.execute('select a from msg').fetchone()[0],2)

    def test_warm_restart(self):
        self.st.add([self.row(i) for i in range(1,71000)])
        original=self.read()
        self.assertEqual(self.st.rebuilt,3)
        self.st.db.close()
        self.st=Store(self.path)
        self.cache={}
        self.assertEqual(self.read(),original)
        self.assertEqual(self.st.hits,3)
        self.st.add([self.row(71000)])
        current=self.read()
        self.assertEqual(self.st.rebuilt,1)
        self.assertEqual(self.st.hits,5)
        self.assertEqual(current['rows'][0]['d'],len(current['daily']))
        for i in (BLOCK,BLOCK+1):
            self.st.add([self.row(i,t=self.base+259200,n=22,edit=1)])
        self.st.remove_messages(1,'g1',[1,BLOCK*2])
        current=self.read()
        self.st.reader=True
        expected=self.st.report(1,date(2020,1,1),date.today(),compare=False)
        for k in expected:
            self.assertEqual(expected[k],current[k],k)
        with self.st.db:
            self.st.db.execute("update rollup set body=x'0011' where part=0")
        self.assertEqual(view_snapshot(self.st,dict(self.q,fresh=True),{})['data'],current)

    def test_publisher_conflict(self):
        from blocks import persist_block
        self.st.add([self.row(i) for i in range(1,151)])
        other=Store(self.path)
        self.addCleanup(other.db.close)
        other.add([self.row(151)])
        persist_block(self.st,(1,'g1',0),'old',b'old',1,(0,0))
        self.assertIsNone(self.st.db.execute('select 1 from rollup').fetchone())
        self.read()
        self.assertTrue(self.st.db.execute('select 1 from rollup').fetchone())
        checked=view_snapshot(self.st,dict(self.q,page='Diagnostics',verify=True),self.cache)
        self.assertTrue(checked['health']['consistent'])

    def test_timezone_and_snapshot(self):
        from unittest.mock import patch
        self.st.add([self.row(i) for i in range(1,201)])
        original=self.read()
        with patch('blocks.zone_key',return_value=('another zone',)):
            self.assertEqual(view_snapshot(self.st,dict(self.q,fresh=True),{})['data'],original)
            self.assertEqual(self.st.rebuilt,2)
        name=snapshot(self.st.db,os.path.dirname(self.path),lambda:False)
        self.st.remove_messages(1,'g1',[1,5])
        restore_snapshot(self.st,os.path.dirname(self.path),os.path.basename(name),lambda:False)
        self.assertEqual(self.read(),original)
        self.assertFalse(self.st.db.execute('select 1 from removed').fetchone())

    def test_out_of_order_edits(self):
        def message(seconds,body):
            return event(1,'g1','group','G',42,self.base,True,'text',body,edit=self.base+seconds)
        self.st.add([message(9,'long text')])
        self.st.add([message(1,'old')])
        self.assertEqual(self.read()['chars'],9)
        self.st.add([message(10,'new')])
        self.assertEqual(self.read()['chars'],3)
        self.st.remove_messages(1,'g1',[42])
        self.assertFalse(self.st.db.execute('select * from edit_clock').fetchall())

    def test_categories(self):
        for a in (1,2):
            self.st.add([event(a,'u'+str(i),'person','Test',1,self.base,True,'text') for i in (2,3,4)])
        for members in [['u2','u3'],['u2','u4']]:
            self.st.change_group(1,dict(title='Group',color='#eeeeee',members=members))
        g=self.st.get('groups:1')[0]
        q=dict(self.q,group=g['uid'])
        self.assertEqual(self.read()['total'],3)
        self.assertEqual(view_snapshot(self.st,q,self.cache)['data']['total'],2)
        with self.assertRaises(ValueError):
            view_snapshot(self.st,dict(q,a=2),self.cache)
        self.st.forget(1,'u2')
        self.assertEqual(view_snapshot(self.st,q,self.cache)['data']['total'],1)
        self.st.change_group(1,dict(uid=g['uid'],remove=True))
        self.assertEqual(len(self.st.get('groups:1')),1)

    def test_eras(self):
        data=dict(lo='2020-01-13',hi='2020-04-30',months={'2020-01':5,'2020-02':5,'2020-03':40,'2020-04':40})
        ranks={'2020-01':[['u1',5,0]],'2020-02':[['u1',4,0]]}
        auto=eras(data,ranks,[])
        self.assertEqual([x['total'] for x in auto],[10,80])
        self.assertEqual(auto[0]['leaders'],[('u1',9)])
        self.assertEqual(sum(x['days'] for x in auto),109)
        save_eras(self.st,1,[dict(month='2020-01',title='One')])
        merged=eras(data,ranks,self.st.get('eras:1'))
        self.assertEqual(len(merged),1)
        self.assertEqual(merged[0]['title'],'One')
        self.assertFalse(self.st.get('eras:2'))

    def test_excluded_edit(self):
        def row(kind='text',age=0,a=1):
            return event(a,'g1','group','G',42,self.base,True,kind,'old',edit=self.base+age if age else False)
        self.st.configure_account(1,dict(skip=['photo']))
        self.st.add([row(a=2),row(age=2),row('photo',1)])
        self.assertEqual(self.read()['total'],1)
        self.st.add([row('photo',3),row(),row(age=2)])
        self.assertEqual(self.read()['total'],0)
        self.st.db.close()
        self.st=Store(self.path)
        self.st.add([row('photo',5),row(age=4)])
        self.assertEqual(self.st.add([row()]),0)
        self.assertEqual(self.st.add([row(age=6)]),1)
        self.assertEqual(self.read()['total'],1)
        self.st.add([row('photo',7)])
        self.st.forget(1)
        self.assertFalse(self.st.db.execute('select * from filtered_edit').fetchall())
        self.assertEqual(self.st.db.execute('select a from msg').fetchall(),[(2,)])

    def test_filtered_rollups(self):
        self.st.add([self.row(i) for i in range(1,40000)])
        self.st.configure_account(1,dict(skip=[KINDS[0]]))
        self.assertEqual(self.read()['total'],39999-39999//7)
        self.st.add([self.row(40000)])
        self.assertEqual(self.read()['total'],40000-40000//7)
        self.assertEqual(self.st.rebuilt,3)
        self.assertEqual(self.st.hits,1)
        self.st.configure_account(1,{})
        self.assertEqual(self.read()['total'],40000)

    def test_same_size_edit(self):
        with self.st.db:
            self.st.put('textOptIn',[1])
        def word(text,age):
            return event(1,'g1','group','G',42,self.base,True,'text',text,edit=self.base+age,analyze=True)
        self.st.add([word('hello',1),word('night',2),word('night',2),word('hello',1)])
        self.assertEqual(self.st.db.execute('select token,n from vocabulary order by token').fetchall(),[('@sample',1),('night',1)])
        self.st.configure_account(1,dict(skip=['photo']))
        self.st.add([event(1,'g1','group','G',42,self.base,True,'photo',edit=self.base+3)])
        self.assertFalse(self.st.db.execute('select * from vocabulary').fetchall())
        self.st.clear(1,self.base,self.base+1)
        self.assertFalse(self.st.db.execute('select * from filtered_edit').fetchall())


    def test_sidebar(self):
        layout=dict(order=list(range(22)),hidden=[3],pinned=[4],folded=[1])
        self.st.save_navigation(1,layout)
        self.st.save_navigation(2,dict(layout,hidden=[]))
        for bad in [dict(hidden=[0]),dict(hidden=[8]),dict(hidden=[4]),dict(pinned=[False]),
                    dict(folded=[4]),dict(order=[1]*22),dict(hidden=[22])]:
            with self.assertRaises(ValueError):
                self.st.save_navigation(1,dict(layout,**bad))
        self.st.db.close()
        self.st=Store(self.path)
        self.assertEqual(view_snapshot(self.st,self.q,{})['navigation'],layout)
        self.st.forget(1)
        self.assertIsNone(self.st.get('navigation:1'))
        self.assertEqual(self.st.get('navigation:2'),dict(layout,hidden=[]))

