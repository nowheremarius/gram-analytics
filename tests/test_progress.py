import unittest
from core import import_progress


class ProgressTest(unittest.TestCase):
    def measure(self,left=300000,pending=20,unknown=False,**changes):
        status=dict(stage='history',total=70,complete=68,scanned=132338,added=100000,
                    saved=158912,partial=False,failed=0)
        status.update(changes)
        return import_progress(status,{'x':left//2,'y':left-left//2}, {'x'} if unknown else set(),{'x','y'},pending)

    def test_large_tail(self):
        p=self.measure()
        self.assertEqual(p['estimate'],432338)
        self.assertEqual(p['percent'],30.6)
        self.assertEqual(p['skipped'],32318)
        self.assertEqual(self.measure(saved=0)['percent'],p['percent'])

    def test_uncertain(self):
        for state in [dict(unknown=True),dict(partial=True),dict(failed=1),dict(stage='dialogs')]:
            p=self.measure(**state)
            for k in ('percent','remaining','estimate'):
                self.assertIsNone(p[k])

    def test_stop_resume_finish(self):
        self.assertEqual(self.measure(left=1,stage='stopped')['percent'],99.9)
        self.assertIsNone(self.measure(left=0,complete=70)['percent'])
        self.assertEqual(self.measure(left=0,complete=70,pending=0,stage='finished')['percent'],100)
        self.assertIsNone(self.measure(left=0,complete=70,pending=0,stage='finished',scanned=0,added=0)['percent'])
