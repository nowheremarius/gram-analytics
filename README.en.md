# Gram Analytics

[Русский](README.md)

A [MawGram Desktop](https://github.com/mawwki/MawGram) plugin for exploring Telegram chat statistics by account, conversation and date range. It stores message metadata in a local SQLite database.

![Gram Analytics showing 30 days of sample activity](screenshots/overview-en.png)

[Activity by day and hour](screenshots/activity-en.png) · [Calendar](screenshots/calendar-en.png)

## Features

- Import history from Telegram or a Telegram Desktop JSON export. Choose chats and dates for each account.
- Compare conversations and date ranges. See reply times, who starts conversations and how long gaps last.
- View attachment counts, voice message duration and reactions.
- Save reports as PNG or PDF and export tables as CSV or JSON.

## Installation

1. Download the `.plugin` file and `SHA256SUMS.txt` from the [2.0.0-beta.3 prerelease](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0-beta.3). [Verify the checksum](docs/installation.md#english).
2. In MawGram, open **Plugins → Install**, select the file and enable the plugin.
3. Choose an account and collection mode. Select **Import** to load earlier messages.

If you already use Gram Analytics, make a SQLite backup in **Diagnostics** first. Then select **Update** on the installed plugin. See [updates and rollback](docs/installation.md#english).

## Compatibility and limitations

Requires Windows, MawGram Desktop with exteraGram plugin support, and Microsoft Edge WebView2 Runtime. The minimum supported MawGram version is unknown.

Results depend on the history Telegram makes available. The all-time overview can omit older channel posts. Select **Channels** or set a date range to include them. See [how the statistics are calculated](docs/methods.md#english).

The database and backups are unencrypted. The plugin stores names, IDs and message metadata. It keeps message text and media files out of the database. See [local data and privacy](PRIVACY.md#english).

## Build from source

Run this command from the repository root with Python 3.11 or 3.12.

```sh
python -B build.py
```

The build writes `Gram Analytics 2.0.0-beta.3.plugin` to the parent directory. [Tests](CONTRIBUTING.md) · [Architecture](docs/architecture.md)

## License

[MIT](LICENSE). [Lucide icon licenses](LUCIDE-LICENSE.txt).
