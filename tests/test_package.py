from pathlib import Path
import ast
import subprocess
import sys
import unittest


class Packaging(unittest.TestCase):
    def test_artifact(self):
        root=Path(__file__).resolve().parents[1]
        version='2.0.0-beta.3'
        package=root.parent/f'Gram Analytics {version}.plugin'
        def build():
            subprocess.run([sys.executable,'-B',str(root/'build.py')],check=True)
            return package.read_bytes()
        first=build()
        self.assertEqual(first,build())
        code=first.decode()
        values={x.targets[0].id:x.value.value for x in ast.parse(code).body
                if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and isinstance(x.value,ast.Constant)}
        self.assertEqual(values['__id__'],'gram_analytics')
        self.assertEqual(values['__version__'],version)
        for marker in ('SCRIPT_HERE','ICONS_HERE','DESIGN_HERE'):
            self.assertNotIn(marker,values['HTML'])
        for marker in ('setupDialog','sidebarHTML','layout-dashboard',version):
            self.assertIn(marker,values['HTML'])
        for filename in ('LICENSE','LUCIDE-LICENSE.txt'):
            for line in (root/filename).read_text('utf8').splitlines():
                self.assertIn('# '+line+'\n',code)
        for filename in ('README.md','README.en.md','CHANGELOG.md','src/core/health.py','src/plugin.py'):
            self.assertIn(version,(root/filename).read_text('utf8'))
