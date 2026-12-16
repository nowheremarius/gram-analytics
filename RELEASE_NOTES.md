# Gram Analytics 2.0.0-beta.1

## English

This is a pre-release for MawGram Desktop on Windows. Use a separate profile with the Python plugin host and WebView2. Keep the previous package and a SQLite snapshot before upgrading.

The beta includes local chat statistics, resumable history import, activity calendars, contact categories and a report builder. Tables export to CSV and JSON. Reports support a single PNG or a PDF with multiple pages.

Open a chat in Analytics to request missing metadata for existing messages. Each run checks up to 100, 500 or 1,000 records. The checkpoint is separate from the main import. The beta also fixes the scope of chat exports and prevents a legacy archive merge from undoing certain exclusions.

Telegram may omit authors, stickers or reactions. The availability of these fields depends on the SDK. Friendship Score is an experimental measure of messaging activity. The database and backups are unencrypted. Native client verification is pending.

[Installation and rollback](INSTALLATION.md) · [Privacy](PRIVACY.md)

## Русский

Это предварительная сборка для MawGram Desktop под Windows. Для проверки нужен отдельный профиль с поддержкой плагинов Python и WebView2. До обновления сохраните прежний пакет и копию базы SQLite.

В сборку входят статистика по чатам, импорт с продолжением, календарь активности, категории контактов и конструктор отчётов. Таблицу можно сохранить в CSV или JSON, одну карточку в PNG, несколько страниц в PDF.

В карточке чата можно запросить недостающие данные уже учтённых сообщений. За один запуск проверяется до 100, 500 или 1 000 записей. Дозагрузка сохраняет свою позицию. Исправлен экспорт из отдельного чата. При объединении с архивом .gram больше не возвращаются сообщения, которые после правки попали под исключение.

Telegram может не передать часть реакций, стикеров и ID авторов. Состав полей зависит от SDK. Экспериментальный Friendship Score описывает активность переписки. База и резервные копии не зашифрованы. Проверка в самом клиенте ещё предстоит.

[Установка и откат](INSTALLATION.md) · [Хранение данных](PRIVACY.md)
