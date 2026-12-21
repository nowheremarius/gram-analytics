import unittest

from achievements import ACHIEVEMENTS, achievement_progress, achievement_score, achievement_snapshot, achievement_update
from journal import journal, save_entry
from core import date, datetime, DAY, Store, event, stamp


class AchievementTests(unittest.TestCase):
    def setUp(self):
        self.st=Store(':memory:')
        self.addCleanup(self.st.db.close)
        
    def test_catalogue_and_boundaries(self):
        self.assertEqual(len(ACHIEVEMENTS),53)
        self.assertEqual(len({r['key'] for r in ACHIEVEMENTS}),53)
        for row in ACHIEVEMENTS:
            with self.subTest(key=row['key']):
                target=row['target']
                self.assertEqual(achievement_progress(target-1,target),(False,1))
                self.assertEqual(achievement_progress(target,target),(True,0))
                self.assertEqual(achievement_progress(target+1,target),(True,0))
    
    def test_reimport_exclusion_account_and_privacy(self):
        now=stamp(date.today())
        rows=[event(1,'u2','person','Synthetic',i+1,now+i,True,'text') for i in range(100)]
        self.st.add(rows)
        self.st.add(rows)
        def sent(a):
            return achievement_snapshot(self.st,a)['items'][0]
        self.assertEqual(sent(1)['value'],100)
        self.assertEqual(sent(1)['crossed'],str(date.today()))
        self.assertFalse(sent(2)['earned'])
        self.assertFalse(achievement_snapshot(self.st,1,True))
        with self.st.db:
            self.st.put('filters:1',{'exclude':['u2']})
        self.assertEqual(sent(1)['value'],0)

    def test_dates_return_and_silence(self):
        start=date(2016,2,29)
        end=date(2026,2,28)
        def get(key,covered):
            stream=[('u2','person',stamp(d),1,'text',10,0) for d in (start,end)]
            return next(r for r in achievement_score(stream,covered,now=end+32*DAY) if r['key']==key)
        self.assertEqual(get('age-10',0)['crossed'],str(end))
        self.assertEqual(get('return-3',0)['crossed'],str(end))
        self.assertFalse(get('silence-30',0)['earned'])
        self.assertEqual(get('silence-30',stamp(end+32*DAY))['crossed'],str(start+30*DAY))
        self.assertEqual(get('starts-100',0)['value'],1)
    
    def test_egg_once_and_pins(self):
        self.assertFalse(achievement_snapshot(self.st,1)['egg'])
        achievement_update(self.st,1,{'action':'egg'})
        self.assertFalse(achievement_snapshot(self.st,1)['egg'])
        with self.st.db:
            self.st.put('achievementEgg:1','ready')
        achievement_update(self.st,1,{'action':'egg'})
        achievement_update(self.st,1,{'action':'egg'})
        self.assertEqual(achievement_snapshot(self.st,1)['egg'],'seen')
        self.assertFalse(achievement_snapshot(self.st,2)['egg'])
        for spec in ACHIEVEMENTS[:3]:
            achievement_update(self.st,1,{'action':'pin','key':spec['key']})
        with self.assertRaises(ValueError):
            achievement_update(self.st,1,{'action':'pin','key':ACHIEVEMENTS[3]['key']})


    def test_initiative_uses_the_same_break_as_social_not_short_session_gap(self):
        base=stamp(date.today()-2*DAY)
        self.st.add([event(7,'u8','person','X',i+1,base+offset*60,True,'text') for i,offset in enumerate((0,60,539,1019))])
        details=achievement_snapshot(self.st,7)
        self.assertEqual(details['gap'],480)
        self.assertEqual(next(x for x in details['items'] if x['key']=='starts-100')['value'],1)
        with self.st.db:self.st.put('rules:7',{'breakHours':2})
        details=achievement_snapshot(self.st,7)
        self.assertEqual(details['gap'],120)
        self.assertEqual(next(x for x in details['items'] if x['key']=='starts-100')['value'],2)

    def test_period_limit_and_freeze(self):
        today=date.today()
        start=today-14*DAY
        end=today+14*DAY
        self.st.add([event(1,'u2','person','Synthetic',1,stamp(start),True,'text')])
        q=dict(kind='goals',title='Limit',start=str(start),end=str(end),target=2,
               direction='limit',period='week',metric='sent')
        save_entry(self.st,1,q)
        def value():
            return journal(self.st,1,{},'Goals')['goals'][0]
        self.assertEqual(value()['result'],'active')
        self.assertEqual(value()['history'][0]['result'],'unknown')
        with self.st.db:
            self.st.put('complete:1',stamp(today))
        self.assertEqual(value()['history'][0]['result'],'success')
        save_entry(self.st,1,dict(q,uid=value()['uid'],state='paused'))
        self.assertEqual(value()['state'],'paused')
        self.assertEqual(value()['paused'],str(today))
        with self.st.db:
            self.st.put('incomplete:1',True)
        self.assertEqual(value()['history'][0]['result'],'unknown')
