# Данные и конфиденциальность

[English](#english)

Gram Analytics хранит статистику в `analytics.db` в каталоге плагина в клиенте. База, резервные копии и экспортированные файлы не зашифрованы.

## Что хранится

- Имена и ID аккаунтов и чатов, ID сообщений, время, направление, длина текста, число слов, сведения о вложениях, ответах, правках и пересылках.
- ID авторов в группах, стикеров и наборов, сведения о реакциях, если Telegram их передал.
- Настройки, даты сбора, выбранные чаты, позиции импорта, заметки, цели, категории и шаблоны отчётов.

При импорте и просмотре переписки клиент получает содержимое сообщений от Telegram. Плагин не записывает в базу тексты сообщений и медиафайлы. Аватарки хранятся в памяти.

Локальный словарь по умолчанию выключен. Он считает слова и эмодзи из фиксированного списка. При отключении плагин удаляет счётчики выбранного аккаунта. Уже созданные копии сохраняются.

## Границы сбора

**Полный режим** включает доступные чаты, в том числе архив. **Персональный** сохраняет личные диалоги и только ваши сообщения в группах, пропуская каналы. Плагин получает страницы групповой истории и фильтрует их на компьютере. В **выборочном режиме** можно указать чаты, категории, исключения и отключить дополнительные метаданные.

При смене режима прежние записи остаются. Фиксированный диапазон дат действует и на новые сообщения. Сокращение срока хранения может удалить старые записи.

## Перед отправкой отчёта

Режим приватности скрывает имена и убирает ID чатов из CSV и JSON. Переключатель на карточке скрывает имена только на этой карточке. По датам и числам иногда можно узнать собеседника. Проверьте файл перед отправкой.

Копии SQLite содержат данные всех аккаунтов. Плагин хранит три последние автоматические копии. Ручными копиями вы управляете сами. [Восстановление](docs/installation.md).

## English

Gram Analytics keeps `analytics.db` in the client’s plugin data directory. The database, backups and exports are unencrypted.

### Stored data

- Account and chat names and IDs, message IDs, timestamps, direction, text length, word count, attachment details, replies, edits and forwards.
- Group author IDs, sticker and sticker set IDs, and reaction data when Telegram provides them.
- Settings, collection dates, selected chats, import checkpoints, notes, goals, categories and report templates.

The client receives message content from Telegram during imports and previews. The plugin keeps message bodies and media files out of the database. Profile pictures stay in memory.

The optional dictionary counts a fixed list of words and emoji. It starts disabled. Turning it off deletes the selected account’s counts. Existing backups remain intact.

### Collection limits

**Full** includes available history and archived chats. **Personal** keeps private conversations and your own group messages, skipping channels. The plugin receives group history pages before filtering them on your computer. **Selective** lets you choose chats, categories, exclusions and optional metadata.

Switching modes preserves existing records. A fixed date range also applies to new messages. Shortening the retention period can delete older records.

### Sharing and backups

Privacy mode masks names and removes chat IDs from CSV and JSON exports. Hiding names on a report card affects only that card. Dates and counts may still identify someone. Review each export before sharing it.

SQLite backups cover all accounts. The plugin keeps the three most recent automatic backups. You manage manual copies separately. See [recovery instructions](docs/installation.md#english).
