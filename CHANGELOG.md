# Changelog

## [2.0.0](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0)

Первый стабильный выпуск ветки 2.0. В нём собраны изменения всех шести предварительных версий.

- **Переписка.** В 21 разделе можно изучить активность по дням и часам, сравнить периоды и чаты, посмотреть время ответа, карту связей и изменение рейтинга собеседников.
- **Наблюдения и цели.** Добавлены персональные наблюдения, годовщины, 53 достижения и отдельные цели с отслеживанием прогресса.
- **Интерфейс.** Интерактивные графики, настраиваемый обзор, закрепление разделов, темы и плотность отображения. Личные диалоги и категории объединены в «Чатах».
- **Отчёты.** Четыре вида отчётов в PNG и PDF. Можно выбрать период, собеседника и скрыть имена. Таблицы выгружаются в CSV и JSON.
- **Большая история.** Обзор и результаты долгих расчётов сохраняются между запусками. При переходе на другую вкладку предыдущий запрос отменяется. Импорт можно приостановить и продолжить.
- **Совместимость.** Обновлены метаданные для exDesktop. Сохранены поддержка MawGram, идентификатор плагина и формат базы.
- **Исправления.** Уточнены границы истории и подсчёт сообщений с фильтрами. Исправлены наложение карточек обзора и обработка запоздавших ответов после закрытия окна.

## 2.0.0-beta.6

- Сохранение прогресса достижений и тяжёлых сводок.
- Прерывание устаревших запросов, фоновый подсчёт сообщений, отмена проверки базы.
- Ускорена загрузка видимых фотографий. Обновление не требует повторного импорта.

## 2.0.0-beta.5

- Указана минимальная версия exDesktop 7.5.3.1. Без этого поля загрузчик отклонял пакет.
- Исправлены автор, описание, значок, платформа и перечень разрешений.
- Добавлено уведомление при недоступном WebView. Устаревшие команды окна и результаты выбора файла отбрасываются.
- Обновлены мастер запуска, подсказки и документация. Схема SQLite и расчёты сохранены.

## 2.0.0-beta.4 · локальная сборка

- Отчёты формируются по запросу; фото загружаются для видимых диалогов.
- Исправлена раскладка обзора, переработаны настройки, диалоги объединены в «Чаты».
- 53 достижения, независимые цели, годовщины, наблюдения, стиль общения, рейтинг и карта.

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
