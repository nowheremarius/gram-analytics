# Gram Analytics

A plugin for [exteraGram Desktop](https://github.com/metawka/exDesktop) and [MawGram](https://github.com/mawwki/MawGram). See who you talk to on Telegram, how often you exchange messages and how that changes over time.

[![2.0.0](https://img.shields.io/badge/version-2.0.0-303030?style=flat-square)](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0) [![Stable](https://img.shields.io/badge/release-stable-555555?style=flat-square)](https://github.com/nowheremarius/gram-analytics/releases/latest) · [Русский](README.md)

**[Download Gram Analytics 2.0.0](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/Gram.Analytics.2.0.0.plugin)** · [SHA-256](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/SHA256SUMS.txt)

![A 30-day overview using sample data](screenshots/overview-en.png)

[Activity by day and hour](screenshots/activity-en.png) · [Calendar](screenshots/calendar-en.png)

## Features

Explore 21 sections covering chat and period comparisons, reply times and changes in your circle of contacts.

- Interactive charts, a contact map and rankings over time.
- Personal insights, anniversaries and [53 achievements](ACHIEVEMENTS.md).
- A customizable overview, themes and pinned sections.
- Four report types in PNG and PDF, plus CSV and JSON exports for tables.

## Installation

Download the `.plugin` file and [check its SHA-256 hash](docs/installation.md#english). Open **Plugins → Install** in your client, select the file, review the scan results and enable Gram Analytics.

## First run

Choose a language and collection mode. To include older messages, open **Import**, check the account and select a date range. You can fetch history from Telegram or use a Telegram Desktop JSON export.

Results depend on the available history. The all-time overview may omit early channel posts. Select **Channels** or set a custom date range to include them. [How statistics are calculated](docs/methods.md)

## Updating

Stop any imports and select **Diagnostics → Back up now**. Save the backup outside the plugin directory. In the plugin list, select **Update** next to Gram Analytics and choose the new file. [Restoring a backup or rolling back](docs/installation.md#english)

## Storage and privacy

Gram Analytics stores names, IDs and message metadata in a local SQLite database. It does not store full message text or media files in the database. The database and backups are unencrypted. [Data and privacy](PRIVACY.md#english)

## Compatibility

On Windows, use exDesktop 7.5.3.1 or later with plugin support and the WebView2 Runtime. MawGram is also supported. Compatibility checks for exDesktop used its SDK.

## Building from source

Run this command from the project root with Python 3.11 or 3.12.

```sh
python -B build.py
```

The build produces `dist/Gram Analytics 2.0.0.plugin`.

[Tests](CONTRIBUTING.md) · [Architecture](docs/architecture.md) · [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE). [Lucide icon licenses](LUCIDE-LICENSE.txt).
