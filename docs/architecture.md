# Architecture

[build.py](../build.py) combines the Python modules, WebView assets and license notices into one readable `.plugin` file. The plugin ID is `gram_analytics`. No HTTP server or API key is needed.

## Requests and storage

[The desktop SDK adapter](../src/plugin.py) resolves peers and dispatches Telegram requests on the main thread through the [desktop SDK](https://github.com/metawka/exDesktop/blob/6969c06095a61e47bea60c6f8243f51579dcb2bf/docs/sdk/desktop-sdk.md). A worker serializes writes to `analytics.db`. A separate reader uses SQLite WAL transactions to build consistent views during imports.

- [core.py](../src/core/core.py) manages accounts, retention, edits and deletions. The `msg` primary key is the account, chat and message ID. `chat` stores the name and category. Deleting a message removes its optional `msg_extra` row. `edit_clock`, `removed` and `filtered_edit` guard against stale updates.
- [sync.py](../src/core/sync.py) schedules requests. [imports.py](../src/core/imports.py) converts SDK and export records. [details.py](../src/core/details.py) handles optional metadata.
- [analysis_ext.py](../src/core/analysis_ext.py) aggregates history. [social.py](../src/core/social.py), [model.py](../src/core/model.py) and [journal.py](../src/core/journal.py) handle conversations, activity scores and calendar entries.

Settings and checkpoints share the `kv` table. A history page and its checkpoint commit together. Full scans use `full:`, restricted scans use `slice:`, and manual history requests use `cursor:`. Metadata requests use `meta:` keys scoped to account, chat and dates. Activity Stats data stays in separate legacy slots without a Telegram account.

Collection settings apply to live events and history imports. Restoring a SQLite backup replaces the database across accounts regardless of collection filters. See [backup formats](installation.md#english).

## Cached views

[blocks.py](../src/core/blocks.py) stores compressed aggregates for eligible blocks of 32,768 message IDs in `rollup`. Tags track the format, time zone and filters. A separate writer checks the chat revision and invalidation counters before publishing a block.

The `summary` table retains up to four all-time overview snapshots of at most 4 MiB each. Reuse requires matching account, schema, algorithm, time zone, date, filters and revisions. Private mode, custom periods and chat-specific views bypass this path. Missing or invalid snapshots trigger a fresh calculation. The reader checks settings and import coverage on each request.

[app.js](../src/web/app.js) handles the interface and WebView bridge. [views.js](../src/web/views.js) validates recent data before displaying it. Sequence numbers discard late replies. Matching fingerprints let the reader acknowledge a request without resending the payload.

The reader keeps up to 12 views within an 8 MiB serialized budget, plus separately bounded chat fragments. The WebView keeps up to 22 responses within an estimated 14 MiB and 50 scroll positions. Closing the panel clears WebView state. Unloading the plugin releases the reader cache.

Additional derived results use up to 32 entries in summary with a fast6 prefix. Each entry is limited to 3,500,000 UTF-8 bytes before wrapping. Store.mark removes invalid results for the changed owner. Only a strictly newer append can keep a score checkpoint. Account resets, archive imports and restores invalidate snapshots. A failed publication never blocks an otherwise valid read.
