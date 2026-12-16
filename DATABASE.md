# SQLite storage

analytics.db uses WAL. The msg primary key is (account, chat, message ID). chat holds the dialog category and display name. msg_extra contains optional metadata and is removed with its message. edit_clock records known edit times. removed and filtered_edit guard against stale deliveries.

rollup stores compressed summaries for eligible ranges of 32,768 message IDs. The cache tag includes format, time zone and filters. revision tracks changes by dialog. Cached results can be rebuilt from the stored events.

kv stores settings and import state. Full import uses full keys. Selected history uses cursor keys. Missing metadata uses meta keys with the account, chat and dates. A completed page and its checkpoint commit together. The separate Activity Stats archive uses legacy slots and is not attributed to a Telegram account.

SQLite snapshots cover all accounts. The .gram merge format omits checkpoints and additional metadata. Use the matching pre-upgrade snapshot for rollback.
