# Установка и обновление

[English](#english)

Скачайте [Gram Analytics 2.0.0](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/Gram.Analytics.2.0.0.plugin) и [SHA256SUMS.txt](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/SHA256SUMS.txt). Откройте PowerShell в папке загрузки и выполните команду.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\Gram.Analytics.2.0.0.plugin'
```

Сравните хеш со строкой для этого файла в `SHA256SUMS.txt`. Если значения различаются, не устанавливайте пакет. Контрольная сумма позволяет проверить целостность файла.

## Первая установка

В exDesktop выберите **Plugins → Install** и откройте `.plugin`. Проверьте результат сканирования, затем включите плагин. Если окно пустое, проверьте поддержку плагинов и наличие WebView2 Runtime.

В мастере выберите язык и режим сбора. Для загрузки прошлых сообщений откройте **Импорт**. Можно запросить историю у Telegram или выбрать JSON из Telegram Desktop. Импорт из Telegram можно приостановить и продолжить с сохранённой позиции.

## Обновление

1. Остановите импорт. Запишите число сообщений и позиции импорта в **Диагностике**.
2. Сохраните старый `.plugin`. Нажмите **Диагностика → Создать копию** и скопируйте готовый файл SQLite за пределы папки плагина. Если команда недоступна, полностью закройте exDesktop и скопируйте каталог данных вместе с файлами WAL и SHM.
3. Выберите **Update** у Gram Analytics и укажите новый пакет. Идентификатор плагина — `gram_analytics`.
4. Проверьте аккаунт, срок хранения и исключения. Запустите проверку в **Диагностике**. Если число сообщений или позиции импорта изменились неожиданно, сохраните обе копии и выясните причину до возобновления импорта.

## Восстановление и откат

**Восстановление SQLite заменяет данные всех аккаунтов.** Поместите копию с исходным именем в папку плагина и выберите её в **Диагностике**. Плагин сначала сохранит текущую базу, поэтому понадобится место ещё для одной копии.

Архив `.gram` объединяет записи с текущей базой. В нём нет позиций импорта и дополнительных метаданных сообщений.

Для отката закройте клиент и используйте старый пакет с соответствующей копией данных в отдельном профиле. Не смешивайте файлы WAL разных копий. Если клиент не позволяет установить старую версию, сохраните текущий профиль и проверьте восстановление в отдельной установке.

## English

Download [Gram Analytics 2.0.0](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/Gram.Analytics.2.0.0.plugin) and [SHA256SUMS.txt](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/SHA256SUMS.txt). Run the PowerShell command at the top of this page in your downloads folder. Compare its output with the matching entry in `SHA256SUMS.txt`. Stop if the hashes differ. A checksum verifies file integrity.

### First install

Open **Plugins → Install** in exDesktop, select the `.plugin` file, review the scan and enable Gram Analytics. If the window stays blank, check plugin support and the WebView2 Runtime.

Choose a language and collection mode. To load older messages, open **Import** and choose Telegram or a Telegram Desktop JSON export. You can pause a Telegram import and resume from the last checkpoint.

### Update

1. Stop the import and note the message count and checkpoints in **Diagnostics**.
2. Keep the previous package. Select **Diagnostics → Back up now** and copy the SQLite file outside the plugin directory. If backup is unavailable, quit exDesktop completely and copy the whole data directory, including any WAL and SHM files.
3. Select **Update** for Gram Analytics and choose the new package. The plugin ID is `gram_analytics`.
4. Check your account, retention period and exclusions. Run the database check in **Diagnostics**. If counts or checkpoints changed unexpectedly, keep both copies and investigate before resuming the import.

### Restore or roll back

**Restoring a SQLite backup replaces data for all accounts.** Put the file in the plugin directory under its original name and select it in **Diagnostics**. Leave enough disk space for the backup of the current database that the plugin makes before restoring.

A `.gram` archive merges records into the current database. It omits checkpoints and extra message metadata.

To roll back, quit exDesktop and use the older package with its matching data copy in a separate profile. Never mix WAL files from different backups. If the client blocks downgrades, keep the current profile intact and test recovery in a separate installation.
