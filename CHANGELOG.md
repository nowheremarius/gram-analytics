# Changelog

## 2.0.0-beta.3

- Исправлена проверка количества сообщений. Публикации за границами выборки и исключения учитываются отдельно. Проверка доступна и для заданного диапазона.
- Исправлено начало самого длинного разговора при совпадающих временных метках. Если не было наблюдаемых начал диалога, показан прочерк. Пропуски в данных о размере файлов больше не считаются нулевым объёмом.
- Friendship Score переименован в индекс активности общения. В профиле видны веса, ограничения, число активных дней и методика. Формула и заданные пользователем коэффициенты сохранены.
- Добавлен проверяемый снимок сводки в существующей SQLite, ограничены кеши и сокращены повторные ответы WebView. Выборка метаданных выполняется пакетами. Загрузка аватарок зависит от видимости элементов.
- Обновлено оформление всех 22 разделов. Добавлены «Графит», поиск настроек, сворачивание панели, перетаскивание в редакторе меню и четыре уровня движения. Светлая тема и пользовательские акценты сохранены.
- На графиках доступны выбор интервала, смена детализации, скрытие рядов, разворачивание и просмотр с клавиатуры. Карточки сводки показывают динамику и абсолютные изменения при доступном сравнении.
- Схема SQLite остаётся версии 2. Перед обновлением сохраните SQLite-копию в «Диагностике» и используйте «Обновить» без удаления плагина.

### English

- Fixed filtered totals, simultaneous-message session dates and unknown values. Documented the activity index without changing its weights.
- Reused revision-checked local summaries, batched metadata reads and limited recent views. Added Graphite, sidebar search and reordering, display density, motion preferences, chart zoom and series controls.
- Back up SQLite in Diagnostics before updating in place. The database schema stays at version 2.

## 2.0.0-beta.2

- Added per-account setup, a compact menu and three collection modes.
- Kept separate history checkpoints for restricted group and date scans.
- Made all-time dates follow the current selection and hid uncertain import estimates.
- Removed a repeated message count during import startup and coalesced progress updates.
- Kept the setup buttons visible in smaller windows and saved menu changes during imports.
- Changed export filenames to avoid collisions between rapid exports.

## 2.0.0-beta.1

- Added bounded requests for missing metadata in an existing chat.
- Scoped CSV and JSON exports to the open chat when applicable.
- Prevented an older .gram archive from restoring messages hidden by later edits.
- Updated Russian and English labels, import prompts and recovery instructions.

Earlier development builds introduced cached history blocks, account-specific settings, the report builder and experimental monthly messaging scores.
