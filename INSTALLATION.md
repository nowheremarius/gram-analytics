# Install, update and roll back

Use an isolated MawGram Desktop test profile. The package requires the Python plugin host and WebView2 on Windows. The plugin does not install dependencies.

Run the following command in PowerShell from the download directory and compare the result with SHA256SUMS.txt.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\Gram Analytics 2.0.0-beta.1.plugin'
```

A matching hash confirms that the file matches the checksum. It does not authenticate the publisher.

For a new installation, select Plugins → Install, review the scan and enable Gram Analytics. If the panel opens blank, check the WebView2 Runtime and MawGram plugin support before importing anything.

## Before updating

1. Stop the test import and wait for the status to settle. Record the message count and saved checkpoints in Diagnostics.
2. Keep the old plugin. In Diagnostics select **Back up now**. Copy the completed SQLite snapshot outside the plugin directory. If this option is unavailable, exit the test client completely and copy the entire data directory, including any WAL and SHM files.
3. Choose Update for the same plugin ID. Check the account, retention settings, message count and checkpoints. Run the database check before resuming the test import.

## Restore

Diagnostics lists snapshots from the plugin directory. Restoring replaces **all accounts** in the database. The plugin first saves a rollback snapshot. Make room for a second copy and keep the original file. A .gram archive merges selected kinds of data across accounts and cannot restore checkpoints.

To roll back, close the test client. Use the previous package and its matching pre-update data directory in a separate profile. Never mix WAL files from two copies. If downgrades are unavailable, keep the current profile intact and use another test environment. Recheck account totals before enabling collection.

# Установка и восстановление

Команда PowerShell выше показывает SHA-256 пакета. Сравните результат со строкой для файла .plugin в SHA256SUMS.txt. Совпадение подтверждает целостность файла. Для проверки происхождения нужен доверенный источник.

Установите пакет через Plugins → Install в отдельном профиле MawGram. Если окно пустое, проверьте наличие WebView2 и поддержку плагинов до запуска импорта.

## Обновление

1. Остановите тестовый импорт. Запишите число сообщений и сохранённых позиций из раздела «Диагностика».
2. Сохраните пакет предыдущей версии. Нажмите «Создать копию» в диагностике. Скопируйте готовый файл SQLite за пределы папки плагина. Если такой команды нет, полностью закройте тестовый клиент и скопируйте всю папку данных вместе с файлами WAL и SHM, если они есть.
3. Выберите Update. Сверьте аккаунт, срок хранения, число сообщений и позиции. Запустите проверку базы. При расхождениях сохраните обе копии и не возобновляйте импорт до выяснения причины.

## Восстановление и откат

В разделе «Диагностика» выберите файл из папки плагина. При восстановлении заменяются данные всех аккаунтов. До замены плагин создаёт копию текущей базы. Оставьте место для второй копии. Архив .gram предназначен для объединения данных и не восстанавливает позиции импорта.

Для отката закройте клиент. В отдельном профиле используйте старый пакет с соответствующей ему папкой данных до обновления. Файлы WAL от разных копий нельзя смешивать. Если клиент не поддерживает понижение версии, сохраните текущий профиль и используйте отдельное тестовое окружение. До возобновления сбора сверьте итоги по каждому аккаунту.
