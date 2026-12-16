# Compatibility

The target is MawGram Desktop on Windows with the desktop Python SDK and WebView2 Runtime. Standard Telegram Desktop and mobile clients are outside the scope of this build.

The local development environment uses CPython 3.12.10 and SQLite 3.49.1. The source targets the [MawGram desktop SDK](https://github.com/mawwki/MawGram/blob/793d78e0bb7f496b83d163dfaa9e03b45ec910b6/docs/sdk/desktop-sdk.md). The repository does not bundle MawGram or its SDK.

Edge with a simulated transport exercises the web interface. Native installation, update notifications, account switching and actual Telegram responses still require a test profile. No minimum MawGram version has been established.

# Совместимость

Целевая среда — Windows и MawGram Desktop с Python SDK и WebView2. Минимальная версия MawGram пока неизвестна. Проверка интерфейса в Edge с имитацией транспорта не подтверждает работу в клиенте. Для установки, обновления, переключения аккаунтов и запросов Telegram нужна проверка в отдельном профиле.
