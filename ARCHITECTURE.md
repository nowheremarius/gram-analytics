# Architecture

The host loads plugin.py through the single file produced by build.py. The main thread resolves Telegram peers and dispatches SDK requests. The worker serializes writes. A separate SQLite reader builds consistent views in WAL mode. A short-lived publishing transaction checks the dialog revision before writing cached blocks.

- core.py manages accounts, retention, deduplication and changes to messages.
- sync.py schedules history requests and checkpoints. imports.py maps SDK and export records. details.py selects missing metadata.
- analysis_ext.py and blocks.py aggregate messages. social.py, model.py and journal.py calculate optional views.
- app.js owns the web interface. The other JavaScript modules supply page components. The bridge sends operation names with account, period and filters. View responses carry a sequence number so that late results can be ignored.

The bridge is internal. It has no public HTTP endpoint. Settings are stored in SQLite. No API key or external configuration file is required. See [storage](DATABASE.md).
