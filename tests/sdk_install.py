"""Run in a fresh process with a desktop SDK on PYTHONPATH. No native client."""
import json, sys, tempfile, types, sqlite3
from pathlib import Path
native=types.ModuleType('_extera')
sys.modules['_extera']=native
native.self_id=lambda:7
native.run_on_main=lambda f,delay:f()
opened=[]
native.webview_open=lambda payload:opened.append(json.loads(payload))
native.webview_close=lambda key:None
native.webview_eval=lambda *a:None
import _compat,extera_host as host,metadata_parser
_compat.install()
pid='gram_analytics'
package=Path(__file__).resolve().parents[1]/'dist'/'Gram Analytics 2.0.0.plugin'
meta=metadata_parser.read_metadata(str(package))
assert meta['author']=='nowheremarius (@marius1337)' and meta['desktop'] and not meta['beta']
assert meta['description'].startswith('Статистика переписок') and not meta['requirements']
assert meta['permissions']==['ui','messages.read','files','intents']
if 'desktop_min_version' in meta:
    import compat_scan
    assert meta['desktop_min_version']=='7.5.3.1'
    print(str(compat_scan.scan(str(package)))[:600])
with tempfile.TemporaryDirectory() as tmp:
    host.PLUGINS_DIR=tmp
    host.SETTINGS_DIR=str(Path(tmp)/'settings')
    host._unknown_allowed=True  # isolated test host only
    host._client_version='7.5.3.1'
    host._install_plugin_importer()
    previous=None
    for path in [*sys.argv[1:],package,package]:
        info=host._install(dict(path=str(path)))
        rec=host._records[pid]
        if previous:
            assert not previous.worker.is_alive() and not previous.reader_thread.is_alive()
        print(info['version'],info['author'],rec.error or 'OK')
        if rec.error and path!=package:
            assert 'minimum exDesktop' in rec.error or 'минимальную' in rec.error
            previous=None
            continue
        assert not rec.error and rec.instance
        previous=rec.instance
        assert previous.ready.wait(6) and previous.worker.is_alive()
        assert previous.create_settings()
        if path==package:
            assert info['author']==meta['author'] and info['description']==meta['description']
            previous.show()
            assert 'Gram Analytics' in opened[-1]['html']
            old=previous.window
            previous.show()
            old._handle(dict(event='message',data=dict(op='cancel')))
            assert not previous.cancel.is_set()
    db=Path(previous.folder)/'analytics.db'
    assert db.is_file()
    host._set_enabled(dict(id=pid,enabled=False))
    assert not previous.worker.is_alive() and not previous.reader_thread.is_alive()
    host._set_enabled(dict(id=pid,enabled=True))
    previous=host._records[pid].instance
    assert previous.ready.wait(6) and previous.worker.is_alive()
    host._delete(dict(id=pid))
    assert not previous.worker.is_alive() and not previous.reader_thread.is_alive()
    assert db.is_file() and not (Path(tmp)/(pid+'.plugin')).exists()
    con=sqlite3.connect(db)
    assert con.execute('pragma quick_check').fetchone()==('ok',)
    con.close()
    print('PASS install, update, reload, stale WebApp, disable, enable, removal, database retained')
