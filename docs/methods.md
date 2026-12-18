# How to read the statistics

Each message is keyed by account, chat and message ID. Delivery of the same ID does not increase totals. Deletions require an identifiable chat and account. Missing updates, inaccessible chats and exclusions can leave gaps.

Dates use the computer’s local time zone. Daily averages include days without messages within the selected range. Duration averages use only records with known durations. Reaction totals refer to the message date and the available snapshot. A missing field is not evidence that nobody reacted. Group rankings cover known user IDs.

Reply time uses the last message before a change of speaker within a conversation. A long break can start a new conversation. Settings control the intervals. Messaging activity index combines available measures of activity using adjustable weights. It requires six active days spanning at least 60 days. Each monthly point uses messages up to that date. It cannot establish trust or closeness.

# Как читать статистику

Сообщение учитывается один раз по сочетанию аккаунта, чата и ID. Для удаления нужны сведения о чате и аккаунте. Пропущенные события, исключения и недоступные диалоги влияют на итоги.

Даты зависят от часового пояса компьютера. Среднее за день включает дни без сообщений в выбранном периоде. Средняя длительность считается только по известным значениям. Реакции отнесены к дате сообщения. Если Telegram не вернул поле, число реакций неизвестно. В рейтинг группы входят только авторы с доступным ID.

Время ответа отсчитывается от последнего сообщения перед сменой автора в разговоре. Интервалы можно изменить в настройках. Индекс активности общения использует доступные показатели переписки и выбранные веса. Для расчёта нужны шесть активных дней с промежутком не меньше 60 дней между первым и последним. Каждая точка графика учитывает сообщения до соответствующей даты. Судить о близости или доверии по этому индексу нельзя.

## Охват и прогноз

Если есть переписки вне каналов, общая сводка начинается с самой ранней из них. Более ранние публикации доступны в фильтре «Каналы». История группы может начинаться до вашего вступления. В персональном режиме плагин отбирает ваши сообщения из полученных страниц истории групп. Без входящих сообщений нельзя оценить участие остальных собеседников.

Скорость рассчитывается за последние три минуты после возобновления. Для прогноза нужны известный остаток и хотя бы шесть замеров за 15 секунд или дольше. При паузах и сетевых ограничениях прогноз скрывается.

## Coverage and timing

The all-time overview starts with the first non-channel conversation when available. Select Channels to include older posts. Group history may predate membership. A custom period keeps its selected start even on empty days. Dates use the local time zone. Personal mode filters downloaded group pages locally. Missing incoming messages change reply times and participation counts.

The rate uses up to 180 seconds since resume. The estimate needs at least six samples over 15 seconds and known remaining counts. Long gaps, rate limits and pauses suppress the estimate. Telegram can change counts during a scan.

## Индекс активности общения / Messaging activity index

Веса по умолчанию — 20, 20, 15, 15, 10, 10, 10. Это настраиваемая описательная шкала. Она не калибрована для психологических выводов. Для каждой доступной компоненты берётся произведение значения на вес. Сумма делится на сумму включённых весов и умножается на 100. Без доступных компонент с положительным весом расчёта нет. Разные наборы доступных компонент ограничивают сравнимость.

Default weights are 20, 20, 15, 15, 10, 10 and 10. The rounded weighted mean uses only available components with positive weights and is scaled to 100. Results with different coverage need care. This descriptive scale has no psychological calibration.

| Компонента / Term | Расчёт / Calculation |
|---|---|
| Ритм / Rhythm | mean(min(g,m)/max(g,m)), g — пауза между активными днями, m — медиана / median active-day gap |
| Стабильность / Stability | Доля непустых окон / occupied fraction of windows W = max(30, 2m), backwards from end |
| Инициатива / Initiation | 2 × меньшая доля начал после заданной паузы / twice the smaller share of starts after the configured break |
| Возвращения / Returns | Завершённые паузы ≥ max(30,3m) / все такие паузы, включая текущую. Completed long gaps divided by all long gaps including an ongoing one |
| Динамика / Trend | min(1, active days in last W / active days in preceding W), два окна и ненулевое основание / two windows and nonzero denominator |
| Баланс / Balance | 2 × min(sent, received) / total |
| Ответы / Replies | mean((median seconds + 1)/(P90 seconds + 1)), ≥10 ответов на сторону / per qualifying side |

Прогноз тишины на 7, 30 или 90 дней использует только завершённые интервалы длиннее уже прошедшей паузы. Сравнивается число пауз, превысивших текущий возраст плюс горизонт, с половиной числа подходящих пауз. Требуются хотя бы 10 подходящих пауз и 10 исторических проверок, причём число верных ответов должно превышать базовый прогноз по предыдущему окну. При равенстве голосов правило строгого большинства выдаёт отрицательный результат. Это не оценка намерений.

The 7, 30 and 90 day gap forecasts use a strict majority of completed gaps longer than the elapsed gap. Each historical test uses its own prefix. The model needs at least 10 matching gaps and 10 trials and must beat persistence. It cannot infer intent.

Для концентрации исходящих личных сообщений HHI = (N × Σp² − 1)/(N − 1), где p — доля получателя, N — число получателей. Для одного получателя выбрано 1, при отсутствии исходящих показатель неизвестен. Сохранение контактов за месяц — размер пересечения со списком предыдущего месяца, делённый на размер предыдущего списка. Пустой знаменатель исключается.

For outgoing private messages, normalized HHI uses recipient shares p and recipient count N. A single recipient is assigned 1. No outgoing sample gives no estimate. Monthly retention divides the intersection by the prior month's active contacts and skips empty denominators.
