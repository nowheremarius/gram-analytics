from datetime import date, timedelta
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/core'))

from model import activity_forecast


class ActivityForecastTests(unittest.TestCase):
    def test_no_probabilities_or_volume_on_short_missing_history(self):
        result=activity_forecast(dict(lo='2024-01-01',hi='2024-01-08',daily={}))
        self.assertIsNone(result['gap'])
        for window in result['windows']:
            self.assertIsNone(window['probability'])
            self.assertIsNone(window['range'])

    def test_nonoverlapping_scored_windows_and_known_volume(self):
        start=date(2022,1,1)
        daily={str(start+timedelta(days=i)):[3,2] for i in range(360)}
        result=activity_forecast(dict(lo=str(start),hi=str(start+timedelta(days=359)),daily=daily))
        self.assertEqual(result['gap'],1)
        self.assertEqual(result['trend'],[150,150])
        self.assertEqual([w['trials'] for w in result['windows']],[41,2])
        self.assertEqual([w['range'] for w in result['windows']],[[35,35],[150,150]])
        self.assertTrue(all(w['probability'] is None for w in result['windows']))
