# Как читать статистику

[English](#english)

## История и даты

Одна запись соответствует сочетанию аккаунта, чата и ID сообщения. Повторная доставка не увеличивает счётчик. Чтобы учесть удаление, плагину нужны аккаунт и чат. Пропущенные обновления, исключения и недоступные чаты могут изменить результат.

В общей сводке за всё время отсчёт начинается с первого сообщения вне каналов, если оно есть. Старые публикации доступны через фильтр **Каналы** или ручной выбор дат. История группы может начинаться до вашего вступления.

Плагин использует местное время компьютера. В среднем за день учитываются и пустые дни выбранного периода. В среднюю длительность входят только записи с известной длительностью. Реакции относятся к дате сообщения и отражают последний доступный снимок. Если Telegram не передал поле, количество неизвестно. В рейтинг авторов группы входят только известные ID.

## Разговоры и ответы

Разговор включает не менее двух сообщений. По умолчанию пауза свыше 30 минут разделяет разговоры. Время ответа отсчитывается от последнего сообщения перед сменой автора в том же разговоре.

Для инициативы действует отдельный порог. По умолчанию после перерыва от восьми часов плагин учитывает, кто написал первым. Первое сообщение выборки пропускается, поскольку длительность предыдущей паузы неизвестна. Оба порога можно изменить.

## Индекс активности общения

Для расчёта нужны шесть активных дней и не менее 60 дней между первым и последним. Каждая точка на графике использует историю с начала периода до этой даты. Индекс описывает переписку. По нему нельзя судить о близости людей или их намерениях.

Каждая составляющая лежит в пределах от 0 до 1. Плагин вычисляет среднее с заданными весами, умножает на 100 и округляет. Недоступные значения и нулевые веса исключаются. Если ничего не осталось, индекс не выводится. При сравнении проверьте, какие составляющие доступны.

Обозначим медиану промежутков между активными днями через `m`. Длина окна `W = max(30, 2m)` дней, порог длинной паузы `L = max(30, 3m)` дней. В таблице указаны исходные веса.

| Показатель | Вес | Расчёт |
|---|---:|---|
| Ритм | 20 | Среднее `min(g, m) / max(g, m)` по промежуткам `g` между активными днями. |
| Стабильность | 20 | Доля окон длиной `W` с сообщениями. Отсчёт от конца периода. |
| Инициатива | 15 | Удвоенная меньшая доля начатых разговоров. |
| Возвращения | 15 | Доля завершённых пауз среди всех пауз от `L` дней, включая текущую. |
| Динамика | 10 | Активные дни за последнее окно, делённые на активные дни за предыдущее, максимум 1. Нужны два окна и ненулевой знаменатель. |
| Баланс сообщений | 10 | Удвоенная меньшая доля входящих и исходящих. |
| Стабильность ответов | 10 | Среднее `(медиана + 1) / (P90 + 1)` в секундах по сторонам с десятью ответами и более. |

## Паузы и распределение сообщений

Для прогноза на 7, 30 или 90 дней плагин выбирает завершённые паузы длиннее текущей. Если больше половины длились дольше текущей паузы плюс выбранный срок, прогноз указывает на продолжение перерыва. При равенстве голосов условие не выполнено. Нужны хотя бы десять похожих пауз и десять проверок на прошлых данных. На каждой проверке используются только известные к тому моменту интервалы. Прогноз показывается, если он чаще верен, чем повтор результата предыдущего окна.

В разделе «Стиль общения» доля сохранившихся контактов равна числу личных чатов, активных в обоих месяцах, делённому на их число в предыдущем месяце. При пустом знаменателе доля неизвестна.

Концентрация исходящих личных сообщений рассчитывается как `HHI = (N × Σp² − 1) / (N − 1)`, где `p` — доля сообщений получателю, `N` — число получателей. Для одного получателя значение равно 1. Если исходящих нет, показатель недоступен.

## Время импорта

Прогресс учитывает проверенные сообщения, включая дубликаты и исключённые записи. Скорость рассчитывается максимум за последние три минуты после возобновления. Для оценки времени нужны известный остаток и минимум шесть замеров за 15 секунд или дольше. При паузах и ограничениях Telegram оценка скрывается.

## English

### History and dates

The account, chat and message ID identify a record. Repeated deliveries count once. A deletion needs a known account and chat. Missed updates, exclusions and inaccessible chats can leave gaps.

The all-time overview starts at the first message outside channels if one exists. Select **Channels** or set a date range to include earlier posts. A group’s history may predate your membership.

Dates use your computer’s local time. Daily averages include empty days in the selected period. Duration averages use records with known durations. Reactions reflect the available snapshot and count toward the message date. A missing field means the count is unknown. Group rankings include authors with known IDs.

### Conversations and replies

A conversation contains at least two messages. By default, gaps over 30 minutes separate conversations. Reply time runs from the last message before a change of speaker to the reply within that conversation.

Initiative uses a separate threshold. By default, the first person to write after a gap of at least eight hours gets a start. The first observed message has no known preceding gap and is skipped. Both thresholds are adjustable.

### Messaging activity index

The index requires six active days spanning at least 60 days. Monthly points use only messages from the start of the period through that date. This index describes messaging activity and cannot measure closeness or intent.

The plugin rounds 100 times the weighted mean of available components. Each component ranges from 0 to 1. Missing terms and zero weights drop out. If none remain, the result is unavailable. Check component coverage before comparing scores.

Let `m` be the median gap between active days. The window is `W = max(30, 2m)` days and the long-gap threshold is `L = max(30, 3m)` days. The weights below are defaults.

| Component | Weight | Calculation |
|---|---:|---|
| Rhythm | 20 | Mean of `min(g, m) / max(g, m)` across active-day gaps `g`. |
| Stability | 20 | Fraction of windows of length `W` with messages, counting backwards from the end. |
| Initiative | 15 | Twice the smaller share of starts. |
| Returns | 15 | Completed gaps of at least `L` days divided by all such gaps, including the current one. |
| Trend | 10 | Active days in the last window divided by active days in the previous window, capped at 1. Requires two windows and a nonzero denominator. |
| Message balance | 10 | Twice the smaller share of sent and received messages. |
| Reply consistency | 10 | Mean of `(median + 1) / (P90 + 1)` in seconds across participants with at least ten replies. |

### Gaps and message distribution

For a horizon of 7, 30 or 90 days the plugin looks at completed gaps longer than the current one. It predicts continued inactivity only if a strict majority exceeded the current gap plus the horizon. It requires at least ten comparable gaps and ten historical trials. Each trial uses only intervals known at the time. The estimate appears only if it beats the baseline of repeating the previous window’s outcome.

Monthly retention divides the number of private chats active in both months by the number active in the previous month. An empty denominator gives no estimate.

For sent messages in private chats, `HHI = (N × Σp² − 1) / (N − 1)`, where `p` is a recipient’s share and `N` is the recipient count. A single recipient gives 1. Without outgoing messages the index is unavailable.

### Import estimates

Progress counts scanned messages including duplicates and exclusions. Speed uses up to three minutes of activity since the last resume. An estimate requires a known remaining count and at least six samples over 15 seconds or more. Pauses and Telegram rate limits suppress the estimate.
