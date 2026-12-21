import ast
from pathlib import Path
import unittest


class DesktopContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        source=(root/'dist'/'Gram Analytics 2.0.0.plugin').read_text('utf8')
        tree=ast.parse(source)
        cls.meta={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
                  and (n.targets[0].id.startswith('__') or n.targets[0].id=='HTML')}
        cls.plugins=[c.name for c in tree.body if isinstance(c,ast.ClassDef)
                     and any(getattr(b,'id',None)=='BasePlugin' for b in c.bases)]

    def test_desktop_loader(self):
        self.assertEqual(self.plugins,['GramAnalytics'])
        self.assertTrue(self.meta['__desktop__'])
        self.assertEqual(self.meta['__desktop_min_version__'],'7.5.3.1')
        self.assertEqual(self.meta['__desktop_os__'],'windows')
        self.assertFalse(self.meta.get('__beta__',False))

    def test_card(self):
        self.assertEqual(self.meta['__author__'],'nowheremarius (@marius1337)')
        self.assertEqual(self.meta['__id__'],'gram_analytics')
        self.assertEqual(self.meta['__name__'],'Gram Analytics')
        self.assertIsInstance(self.meta['__description__'],str)
        self.assertNotIn('MawGram',self.meta['__description__']+self.meta['HTML'])

    def test_permissions_and_content(self):
        self.assertEqual(set(self.meta['__permissions__']),{'ui','messages.read','files','intents'})
        self.assertFalse(self.meta.get('__requirements__'))
        self.assertIn("connect-src 'none'",self.meta['HTML'])
        self.assertIn("img-src data:",self.meta['HTML'])

