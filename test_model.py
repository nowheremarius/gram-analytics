import unittest
from model import *


class ModelTest(unittest.TestCase):
    def result(self,gap,one_sided=False):
        end=date(2025,1,1)
        data=dict(hi=str(end),daily={str(end-i*gap*DAY):[1,1] for i in range(91)},sent=182 if one_sided else 91,total=182)
        info=dict(starts=[0,90] if one_sided else [45,45],responses=[None,None])
        return relationship(data,info,WEIGHTS)

    def test_sparse(self):
        self.assertEqual(self.result(1)['score'],self.result(30)['score'])
        self.assertLess(self.result(1,True)['score'],self.result(1)['score'])
        self.assertEqual(self.result(30)['score'],100)
        self.assertIsNone(self.result(1)['forecast'][0]['estimate'])

    def test_backtest(self):
        days=list(range(0,751,30))
        result=silence_test(days,750,7)
        self.assertGreater(result['trials'],10)
        self.assertGreater(result['hits'],result['baseline'])
        self.assertTrue(result['estimate'])
        self.assertRaises(ValueError,model_settings,dict(weights=[0]*7))
