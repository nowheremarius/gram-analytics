# Architecture

The plugin engine loads the single .plugin file produced by build.py. The main thread resolves Telegram peers and dispatches SDK requests. The worker serializes writes. A separate SQLite reader builds consistent views in WAL mode. A short-lived publishing transaction checks the dialog revision before writing cached blocks.

- core.py manages accounts, retention, deduplication and changes to messages.
- sync.py schedules history requests and checkpoints. imports.py maps SDK and export records. details.py selects missing metadata.
- analysis_ext.py and blocks.py aggregate messages. social.py, model.py and journal.py calculate optional views.
- app.js owns the web interface. The other JavaScript modules supply page components. The bridge sends operation names with account, period and filters. View responses carry a sequence number so that late results can be ignored.

The bridge is internal. It has no public HTTP endpoint. Settings are stored in SQLite. No API key or external configuration file is required.

Python modules live in src/core, the host adapter in src/plugin.py and the WebView assets in src/web. MawGram Desktop runs exteraGram plugins through its desktop compatibility layer. The [host documentation](https://github.com/mawwki/MawGram/blob/793d78e0bb7f496b83d163dfaa9e03b45ec910b6/docs/sdk/desktop-sdk.md) describes the supported SDK surface. Gram Analytics uses Telegram history requests through that layer and a separate internal bridge for WebView commands.

The collection policy applies to live events and history for each account. Restoring a backup bypasses collection filters.

## SQLite storage

analytics.db uses WAL. The msg primary key is (account, chat, message ID). chat holds the dialog category and display name. msg_extra contains optional metadata and is removed with its message. edit_clock records known edit times. removed and filtered_edit guard against stale deliveries.

rollup stores compressed summaries for eligible ranges of 32,768 message IDs. The cache tag includes format, time zone and filters. revision tracks changes by dialog. Cached results can be rebuilt from the stored events.

kv stores settings and import state. Full imports use `full:` keys. Personal group scans, bounded dates and reduced metadata use separate `slice:` keys. Manual history requests use `cursor:` keys. Missing metadata uses meta keys with the account, chat and dates. A completed page and its checkpoint commit together. The separate Activity Stats archive uses legacy slots and is not attributed to a Telegram account.

SQLite snapshots cover all accounts. The .gram merge format omits checkpoints and additional metadata. Use the matching pre-upgrade snapshot for rollback.

## Beta 3 view lifecycle

The existing summary table can retain four all-time overview payloads of at most 512 KiB each. The key covers the account, schema, algorithm, time zone, revisions, epoch, date and filters. Policy, import status and coverage are read anew. A short independent writer checks revisions and epochs before publication. A stale or malformed payload falls back to the normal scan. Private and filtered requests bypass the persistent overview path.

The reader keeps at most 12 views with an 8 MiB serialized budget plus separately bounded fragments. The WebView keeps at most 10 responses within a 6 MiB estimate and 50 scroll states. It renders recent entries immediately and revalidates through the bridge. Identical replies carry an acknowledgement. A new sequence supersedes the old one. Closing the panel clears client state. The reader cache is released on plugin unload.
