# Data handling

The plugin keeps analytics.db in its MawGram data directory. Account and chat IDs, names, message IDs, timestamps, direction, length, word count, attachment details and activity flags can identify people. Group authors, reaction counts and sticker IDs are stored when available. Notes, goals, category names and template names may contain personal information.

The database does not store message bodies or media files. History requests and previews receive message content through MawGram. The optional dictionary counts a fixed list of words and emoji locally. Turning it off deletes the current account’s counts. Existing backup files remain. Profile pictures are held in memory.

Privacy mode masks visible names and removes chat IDs from CSV and JSON. Dates and counts can still identify people. Hiding names on a report card only affects that card. Check every export before sharing it.

SQLite backups include all accounts. The database, backups and exports are unencrypted. Keep them out of source control. Scheduled backups retain the three most recent automatic copies. Manual copies are managed separately.

Collection preferences include selected chat IDs and dates. Personal mode receives group pages from Telegram before filtering them on the device. Changing collection modes preserves existing messages. A date range also limits live collection. Review the range when you want to collect newer activity.

# Хранение данных

Плагин хранит в analytics.db имена, ID аккаунтов, чатов и сообщений, даты, направление сообщений, их длину и число слов. Если Telegram передал дополнительные поля, в базе могут быть ID авторов групп, стикеров и наборов, сведения о реакциях и вложениях. В заметках и названиях категорий тоже могут быть личные сведения.

При импорте и просмотре чата MawGram получает текст сообщений. Плагин не записывает в базу тексты переписки и медиафайлы. Аватарки остаются в оперативной памяти. Словарь по умолчанию выключен. При отключении удаляются его счётчики для выбранного аккаунта. Ранее сделанные копии сохраняются.

Режим приватности заменяет имена и убирает ID чатов из CSV и JSON. По точным датам и числам всё ещё можно узнать человека. Проверьте файл перед отправкой.

Копии SQLite содержат данные всех аккаунтов. База и выгруженные файлы не зашифрованы. Плагин оставляет три последние автоматические копии. Копии, созданные вручную, хранятся отдельно.

В настройках сбора сохраняются ID выбранных чатов и даты. В персональном режиме плагин получает страницы истории групп от Telegram и фильтрует сообщения на компьютере. Смена режима сохраняет прежнюю историю. Если задан период, новые сообщения за его пределами в базу не попадут.
