# Changelog

## [2.0.0-beta.3](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0-beta.3)

- Fixed message count checks for date ranges, excluded messages and older channel posts.
- Fixed the start of the longest conversation when messages share a timestamp. Missing file sizes and unobserved conversation starts now appear as unknown.
- Renamed Friendship Score to Messaging activity index. The profile shows weights and active days. The formula and saved weights are unchanged.
- Saved overview snapshots for reuse, batched metadata reads and limited the number of cached pages. Avatars load as they come into view.
- Added the Graphite theme, a collapsible sidebar, menu reordering, settings search and motion controls.
- Added chart zoom, series toggles, keyboard navigation and period comparisons on the overview.

The SQLite schema stays at version 2. [Back up the database before updating](docs/installation.md#update).

## [2.0.0-beta.2](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0-beta.2)

- Added per-account setup, three collection modes and a compact menu. Menu changes persist during imports.
- Separated checkpoints for restricted imports. Progress counts scanned messages and hides uncertain estimates.
- Adjusted all-time dates to the selection. The general overview skips channel posts that predate the first conversation outside channels.
- Removed a duplicate count at import startup and reduced progress updates.
- Kept setup buttons visible in small windows and fixed filename collisions during consecutive exports.

## 2.0.0-beta.1

- Limited requests for missing metadata in existing chats.
- Scoped CSV and JSON exports to the open chat where applicable.
- Prevented older `.gram` archives from restoring messages hidden by later edits.
- Revised Russian and English labels, import prompts and recovery instructions.

Earlier builds introduced history caching, account settings, the report builder and experimental monthly scores.
