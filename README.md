# Gram Analytics

Плагин для [exteraGram Desktop](https://github.com/metawka/exDesktop) и [MawGram](https://github.com/mawwki/MawGram). Показывает, с кем и как часто вы общаетесь в Telegram и как меняется активность со временем.

[![2.0.0](https://img.shields.io/badge/version-2.0.0-303030?style=flat-square)](https://github.com/nowheremarius/gram-analytics/releases/tag/v2.0.0) [![Stable](https://img.shields.io/badge/release-stable-555555?style=flat-square)](https://github.com/nowheremarius/gram-analytics/releases/latest) · [English](README.en.md)

**[Скачать Gram Analytics 2.0.0](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/Gram.Analytics.2.0.0.plugin)** · [SHA-256](https://github.com/nowheremarius/gram-analytics/releases/download/v2.0.0/SHA256SUMS.txt)

![Обзор за 30 дней на демонстрационных данных](screenshots/overview-ru.png)

[Активность по дням и часам](screenshots/activity-ru.png) · [Календарь](screenshots/calendar-ru.png)

## Возможности

В 21 разделе можно сравнить чаты и периоды, посмотреть время ответа и проследить, как меняется круг общения.

- Интерактивные графики, карта связей и рейтинг собеседников в динамике.
- Персональные наблюдения, годовщины и [53 достижения](ACHIEVEMENTS.md).
- Настраиваемый обзор, темы и закреплённые разделы.
- Четыре вида отчётов в PNG и PDF. Таблицы можно сохранить в CSV и JSON.

## Установка

Скачайте файл `.plugin` и [сверьте SHA-256](docs/installation.md). В клиенте откройте **Plugins → Install**, выберите файл, проверьте результат сканирования и включите Gram Analytics.

## Первый запуск

Выберите язык и режим сбора. Для загрузки старых сообщений откройте **Импорт**, проверьте аккаунт и укажите период. Можно запросить историю у Telegram или выбрать JSON из экспорта Telegram Desktop.

Статистика зависит от доступной истории. В обзоре за всё время ранние публикации каналов могут не учитываться. Чтобы увидеть их, выберите **Каналы** или задайте даты вручную. [Методика расчётов](docs/methods.md)

## Обновление

Остановите импорт и выберите **Диагностика → Создать копию**. Сохраните копию вне каталога плагина. В списке плагинов нажмите **Update** у Gram Analytics и укажите новый файл. [Восстановление данных и откат](docs/installation.md)

## Данные и конфиденциальность

Плагин хранит имена, идентификаторы и характеристики сообщений в локальной базе SQLite. Полные тексты сообщений и медиафайлы в неё не записываются. База и резервные копии не зашифрованы. [Подробнее о хранении данных](PRIVACY.md)

## Совместимость

Для Windows нужны exDesktop версии 7.5.3.1 или новее с поддержкой плагинов и WebView2 Runtime. Также поддерживается MawGram. Совместимость с exDesktop проверялась на уровне SDK.

## Сборка

В корне проекта выполните команду с Python 3.11 или 3.12.

```sh
python -B build.py
```

Готовый файл — `dist/Gram Analytics 2.0.0.plugin`.

[Тесты](CONTRIBUTING.md) · [Устройство плагина](docs/architecture.md) · [История версий](CHANGELOG.md)

## Лицензия

[MIT](LICENSE). [Лицензии значков Lucide](LUCIDE-LICENSE.txt).
