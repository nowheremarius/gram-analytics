# Gram Analytics

English · [Русский](README.ru.md)

Gram Analytics 2.0.0-beta.2 is a local Telegram analytics plugin for MawGram Desktop. Explore how your conversations change over time and turn selected periods into reports.

![Overview with synthetic conversations](screenshots/overview-en.png)

## Features

- Compare private chats, groups and channels. Explore [hourly activity](screenshots/activity-en.png), the [calendar](screenshots/calendar-en.png), voice messages and media.
- Follow reply times, conversation starters and changes in your contact list. Friendship Score describes messaging patterns only.
- Create Wrapped cards and multi-page PDF reports. Export tables as CSV or JSON.

## Installation

Compare the plugin’s SHA-256 with SHA256SUMS.txt. In Plugins, choose Install, review the scan and enable Gram Analytics. For upgrades, keep a backup and choose Update. See [installation and rollback](docs/installation.md).

## First launch

Select an account, language, theme, menu and import speed. Reopen the wizard from Settings. The toolbar switches between basic and advanced menus without changing collection.

## Import

Start history import separately. Full covers available conversations including archived chats. Personal keeps private conversations and your own group messages, skipping channels. Group filtering happens locally. Selective lets you choose chats, categories and extra metadata. Choose all time, a fixed range or new messages only. The range also applies to incoming events. Switching modes retains existing data.

All time starts with the first matching message, which may predate your membership in a group. Missing history affects [calculations](docs/methods.md).

## Compatibility

Targets Windows with MawGram Desktop, its exteraGram-compatible plugin engine and WebView2. The minimum client version is unknown. Tests use Python 3.12 and a simulated transport in Edge. See [architecture](docs/architecture.md).

## Storage

SQLite and backups are unencrypted. Message bodies and media files are excluded from the database. Backups include all accounts. Read the [privacy notes](PRIVACY.md) before sharing reports.

## Build

Run `python -B build.py` with Python 3.12. The package appears one directory above the checkout. See [development and tests](CONTRIBUTING.md).

## License

[MIT](LICENSE) · [Lucide notices](LUCIDE-LICENSE.txt)
