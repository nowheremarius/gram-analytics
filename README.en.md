# Gram Analytics

Gram Analytics is a MawGram Desktop plugin that keeps Telegram chat statistics on your computer. Look up one conversation, compare two summers or see how your circle of contacts has changed over the years.

[Русский](README.md) · English

![Incoming and outgoing messages on the Overview page, using sample data](screenshots/overview-en.png)

## New in 2.0.0-beta.3

Choose Monochrome, Graphite or Light in Settings. Select the density and motion level and save the appearance. Click the app name to collapse the sidebar. Ctrl+K searches pages and chats.

Drag over a chart to zoom. Click 1:1 to reset the interval or click a series name to hide it. Switch back to Days to inspect a long series. Grouping affects only the chart.

Before updating, save a SQLite backup in Diagnostics. Use Update with the same plugin ID. See the [installation guide](docs/installation.md).

## What you can explore

**Account activity.** Choose and arrange the cards on the Overview page. Now shows message counts for the current hour, today and the week so far. Compare periods shows the difference between any two date ranges. Use daily averages when the periods differ in length.

**Chats and contacts.** Find someone in the contact or chat rankings, pin their conversation or open its statistics. Create a category for friends or coworkers and use it as a filter. View private chats, groups, channels, bots and Saved Messages separately. In groups, the author ranking lists participants by ID when Telegram supplies it.

**Who starts the conversation?** Relationships shows who tends to write first and how long each person usually takes to reply. You can set the length of the break that starts a new conversation. Messaging patterns (Communication DNA) tracks the share of outgoing messages sent to your top three contacts and how many contacts carry over from month to month. Pick a chat on the contact map to explore it.

In a private chat, you can turn on the experimental Messaging activity index, adjust the weights and see how each measure contributes to the monthly score. It describes messaging habits. It cannot tell you how close two people are. See [how the calculations work](docs/methods.md).

**Timing.** The [heatmap](screenshots/activity-en.png) shows when chats get busy on weekdays and weekends. Pick a day in the [calendar](screenshots/calendar-en.png) to leave a note. Insights highlights patterns in the selected period. Records lists peak months, active streaks and outgoing message milestones. Where the original message is available, you can jump to it. Goals tracks your progress and earned achievements.

**Messages and media.** Explore text length, replies, forwards, edits and the mix of attachments. Media counts photos, videos, video messages, voice messages, audio, documents, GIFs and stickers separately. Check voice message duration, look up sticker and pack rankings by ID, or see your reactions and those others left on your messages. An optional local dictionary counts words and emoji from a fixed list.

**Account history.** Follow changes on the timeline or play the monthly rankings as an animation. Rewind shows activity on the same date across different years. The Museum brings together first conversations, anniversaries and communication eras. It suggests where one era ends and another begins based on activity and changes in your contacts. You can move the boundaries yourself.

**Reports.** Choose Telegram Wrapped for a year, a custom date range report, Friendship Wrapped for one contact or Telegram Passport. In the report builder, combine pages covering the overview, top chats, message balance and media statistics. Save the layout as a template. Export cards as PNG, multi-page reports as PDF and tables as CSV or JSON.

## Installation

1. Use the `.plugin` file for `2.0.0-beta.3` and `SHA256SUMS.txt` from the same distribution. [Verify the SHA-256 checksum](docs/installation.md).
2. In MawGram, open **Plugins → Install**, select the file, review the scan and enable Gram Analytics.
3. If you already have Gram Analytics, make a backup in Diagnostics first. Use **Update** to replace the package without uninstalling the previous version.

## First launch

Choose a language, a light or dark theme, an accent color and collection settings. You can skip the wizard and reopen it in Settings.

The basic menu includes Overview, Messages, Contacts, Activity, Media, Settings and Diagnostics. Switch to the advanced menu in the toolbar for all 22 sections. You can pin, hide and reorder menu items. Press `Ctrl+K` to find a page or chat and `F1` for help.

## Import and storage

Select an account and choose which messages to keep.

| Mode | What gets saved |
| --- | --- |
| Full | Available history, including archived chats and other people's group messages. |
| Personal | Both sides of private chats and only your own messages in groups. Channels are skipped. Group history is filtered on your computer. |
| Selective | Chats and categories you choose, minus any exclusions. You can turn off extra details about reactions, stickers and authors. |

Start an import separately to add older messages. Choose all available history, a date range or new messages only. A fixed date range also applies to new events. Switching modes keeps previously collected data.

Click Import to fetch history from Telegram. Choose Economy, Standard, Fast or Adaptive, or set the request interval yourself. You can pause the import and resume from a saved checkpoint. You can also load a Telegram Desktop JSON export.

The progress bar tracks messages scanned during the current run. Completed chats have a separate counter. Duplicates and filtered messages count as scanned but do not increase the number added. When the remaining volume is unknown, the plugin shows neither a percentage nor a time estimate.

When you have conversations outside channels, the all-time overview excludes channel posts from before the first of those conversations. Select Channels or set a custom date range to include earlier posts. Group history may predate your membership. Telegram sometimes omits metadata. Open a chat's statistics to request missing details for specific dates.

**The SQLite database and backups are unencrypted.** The plugin stores IDs, names, dates and message attributes. It keeps message bodies and media files out of the database. Privacy mode masks names, though dates and counts can still identify people. Use Diagnostics to check the database, make a backup or restore one. Restoring replaces data for all accounts. See [data handling](PRIVACY.md).

## Compatibility

Gram Analytics targets Windows with MawGram Desktop, its exteraGram SDK compatibility layer and Microsoft Edge WebView2 Runtime. The minimum client version is unknown.

## Build from source

Run `python -B build.py` from the repository root with Python 3.11–3.12. The `.plugin` file appears one directory above the checkout. See the [developer instructions](CONTRIBUTING.md).

## License

[MIT](LICENSE) · [Lucide icon notices](LUCIDE-LICENSE.txt)
