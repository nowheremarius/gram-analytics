from pathlib import Path
import json

root=Path(__file__).parent
def read(name):
    directory=('src' if name=='plugin.py' else 'src/core' if name.endswith('.py') else
               'src/web' if name.endswith(('.html','.js','.json')) else '.')
    return (root/directory/name).read_text(encoding='utf-8').replace('from details import *','').replace('from blocks import *','').replace('from model import *','').replace('from social import *','').replace('from journal import *','').replace('from health import *','').replace('from core import *','').replace('from imports import *','').replace('from sync import FullImport, AvatarRefresh','').replace('from analysis_ext import extended_report, view_snapshot, conversation_start','')

html=read('index.html').replace('ICONS_HERE',json.dumps(json.loads(read('icons.json')))).replace('SCRIPT_HERE',read('builder.js')+'\n'+read('metadata.js')+'\n'+read('setup.js')+'\n'+read('nav.js')+'\n'+read('museum.js')+'\n'+read('groups.js')+'\n'+read('dashboard.js')+'\n'+read('dna.js')+'\n'+read('calendar.js')+'\n'+read('studio.js')+'\n'+read('polish.js')+'\n'+read('extensions.js')+'\n'+read('app.js'))
header="""__id__ = "gram_analytics"
__desktop__ = True
__name__ = "Gram Analytics"
__description__ = "Статистика чатов и отчёты по истории Telegram. Local chat statistics and reports."
__author__ = "Gram Analytics"
__version__ = "2.0.0-beta.2"

"""
code=header+read('core.py')+read('details.py')+read('blocks.py')+read('health.py')+read('journal.py')+read('social.py')+read('model.py')+read('analysis_ext.py')+read('imports.py')+read('sync.py')+read('plugin.py')+'\nHTML = r\'\'\''+html+"'''\n"+'\n'.join('# '+line for line in (read('LICENSE')+'\n'+read('LUCIDE-LICENSE.txt')).splitlines())+'\n'
compile(code,'Gram Analytics 2.0.0-beta.2.plugin','exec')
(root.parent/'Gram Analytics 2.0.0-beta.2.plugin').write_text(code,encoding='utf-8',newline='\n')

