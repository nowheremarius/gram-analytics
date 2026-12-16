# Gram Analytics

[Русский](README.md)

Gram Analytics is a local chat statistics plugin for MawGram Desktop. Pick an account and a date range to see message counts, daily activity and reply times. The plugin stores statistics in a local SQLite database.

2.0.0-beta.1 is a test build. Native MawGram testing is still pending.

![Overview with synthetic conversations](screens/overview-en.png)

[Hourly activity](screens/activity-en.png) · [Calendar](screens/calendar-en.png)

## Features

- Compare incoming and outgoing messages, media types and voice message duration.
- Review activity in private chats and groups. Group rankings use author IDs when available.
- Inspect reactions and stickers. You can request missing details for messages already in the database.
- Browse monthly trends and anniversaries. The optional Friendship Score tracks messaging patterns. It is experimental and off by default.
- Export tables as CSV or JSON, save a card as PNG or arrange several pages in a PDF.

## Install

Use a Windows test profile with MawGram Desktop, its Python plugin host and the WebView2 Runtime. Standard Telegram Desktop does not load this plugin. See [compatibility](COMPATIBILITY.md) for the test environment.

1. Check the SHA-256 digest of `Gram Analytics 2.0.0-beta.1.plugin` against the supplied checksum.
2. Open Plugins → Install in MawGram. Select the file, review the scan and enable the plugin.
3. Open Gram Analytics from the sidebar. Review the selected account, retention period and exclusions in Settings.

## Import history

Skip the import to start with new messages. To include past conversations, select **Load history** on Overview. A full import checks accessible chats, including the archive. Start with Adaptive speed. You can minimize the statistics window while MawGram is running.

Use **Resume import** after a stop. Diagnostics lists unfinished chats. To fetch missing metadata, open a chat in Analytics and select a date range. **Fetch missing details** checks up to 100, 500 or 1,000 existing messages per run. Resume with the same chat and dates. This operation has its own checkpoint.

## Update

Keep your previous plugin file. In Diagnostics, create a SQLite backup and wait for it to finish. Use Update in MawGram without uninstalling the previous build. A .gram archive does not include import checkpoints. See [installation and rollback](INSTALLATION.md).

## Privacy and limitations

Local records include names, IDs, timestamps and message attributes. A chat preview requests text from Telegram. The statistics database does not store message bodies. The database and its backups are unencrypted.

Privacy mode replaces names and omits chat IDs from exported tables. Exact dates and counts remain. Review files before sharing. See [data handling](PRIVACY.md).

Deleted messages and inaccessible chats can leave gaps. Reaction counts belong to the message date and can change after the last request. The first calculation can take a while on large databases. [Methods](METHODS.md) · [Roadmap](ROADMAP.md).

## License

The owner has not chosen a license for the plugin code. See [LUCIDE-LICENSE.txt](LUCIDE-LICENSE.txt) for the icon notices.
