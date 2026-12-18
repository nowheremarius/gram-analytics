'use strict';
let compareRange = null;

function comparePage() {
  const values = [...(compareRange || [ago(59), ago(30)]), ...(compareRange ? [D.lo, D.hi] : [ago(29), ago(0)])];
  const fields = values.map((d, i) => '<input type="date" id="comp' + (i + 1) + '" value="' + d + '" max="' + ago(0) + '">');
  const controls = panel(T('Два периода', 'Two periods'), '<div class="row">A ' + fields[0] + fields[1] + ' B ' + fields[2] +
    fields[3] + btn('compareApply', T('Сравнить', 'Compare'), 'activity', 'primary') + '</div>');
  if (!R.comparison) return controls;
  const A = R.comparison.data,
    B = D;

  function summary(d, info) {
    let peers = Object.values(info),
      average = 0,
      n = 0;
    for (let peer of peers) {
      const r = peer.responses[1];
      if (r) {
        average += r.mean * r.n;
        n += r.n
      }
    }
    return [d.total, d.sent, d.total - d.sent, d.total / d.days, d.people, d.rows.length, d.rows.reduce((x, r) => x + r.m, 0),
      peers.reduce((x, v) => x + v.sessions, 0), peers.reduce((x, v) => x + v.duration, 0) / 60, n ? average / n : null]
  }
  const aa = summary(A, R.comparison.social),
    bb = summary(B, social());
  const names = [total(), sent(), inc(), T('В день', 'Daily average'), title(2), title(3), title(5), T('Разговоры', 'Sessions'),
    T('Минут', 'Minutes'), T('Ваш ответ, с', 'Your response, s')];
  const rows = names.map((label, i) => {
    let x = aa[i],
      y = bb[i];
    return line(label, x == null || y == null ? '—' : fmt(x) + ' → ' + fmt(y) + ' · Δ ' + fmt(y - x) + ' · ' + change(y,
      x) + ([0, 1, 2, 6, 7, 8].includes(i) ? ' · ' + change(y / B.days, x / A.days) + T(' в день', ' per day') : ''))
  });
  const ranks = new Map(A.rows.filter(r => r.cat === 'person').map((r, i) => [r.c, i + 1]));
  const current = B.rows.filter(r => r.cat === 'person'),
    retained = current.filter(r => ranks.has(r.c)).length;
  return controls + grid(panel(T('А и Б · разница и изменение за день', 'A to B · change and daily rate'), rows.join('')) +
    panel(T('Позиции в рейтинге', 'Contact rankings'), line(T('В обоих периодах', 'In both periods'), pct(retained, ranks
      .size)) + line(T('Только в B', 'B only'), current.length - retained) + line(T('Только в A', 'A only'), ranks.size -
      retained) + current.slice(0, 20).map((r, i) => line(r.name, (ranks.get(r.c) || '—') + ' → ' + (i + 1))).join('')))
}

function pulsePage() {
  const labels = [T('Текущий час', 'This hour'), T('Сегодня', 'Today'), T('С понедельника', 'Since Monday')];
  return '<p class="muted">' + T('Обновляется каждые 15 секунд по сохранённым событиям.',
    'Refreshes every 15 seconds from committed events.') + '</p>' + grid(R.journal.pulse.map(([i, s, n], j) => panel(labels[
    j], '<div class="metric">' + fmt(i + s) + '</div>' + line(sent(), fmt(s)) + line(inc(), fmt(i)) + line(title(3), fmt(
      n)))).join('') + (D.total ? hours() : ''))
}

function responsePanel(v) {
  if (!v?.responses) return '';
  const seconds = x => fmt(x) + T(' с', ' s');
  const side = i => i ? T('Ваши ответы', 'Your replies') : T('Ответы собеседника', 'Contact replies');
  let cards = [1, 0].map(i => {
    let d = v.responses[i];
    return panel(side(i), d ? line(T('Смена автора', 'Turns'), fmt(d.n)) + line(T('Среднее', 'Mean'), seconds(d.mean)) +
      line(T('Медиана', 'Median'), seconds(d.median)) + line('P90', seconds(d.p90)) + line(T('Самый быстрый', 'Fastest'),
        seconds(d.fast)) +
      chart(['≤10s', '11–60s', '1–5m', '5–15m', '>15m'], [d.bins], [side(i)], true) : emptyList())
  }).join('');
  const series = (data, heading) => {
    let keys = Object.keys(data || {}).sort((a, b) => a.localeCompare(b, undefined, {
      numeric: true
    }));
    if (!keys.length) return '';
    return panel(heading, '<div class="choice">' + keys.map(k => line(k.includes('-') ? monthName(k) : k + ':00', [1, 0].map(
      i => {
        const [s, n] = data[k][i];
        return n ? seconds(s / n) : '—'
      }).join(' / '))).join('') + '</div>')
  };
  return '<div class="between"><h2>' + T('Время ответа', 'Reply times') + '</h2>' + btn('setRules', T('Интервалы', 'Intervals'),
      'settings-2') + '</div><p class="muted">' + T(
      'Время от конца серии сообщений до ответа другого участника в том же разговоре. Сначала указано ваше время, затем время собеседника.',
      'Time from the last message in a series to the other person’s reply in the same conversation. Your reply time appears first.'
      ) + '</p>' +
    grid(cards + series(v.responseMonths, T('По месяцам', 'By month')) + series(v.responseHours, T('Время ответа по часам',
        'Reply times by hour')) +
      (v.sessionSpan ? panel(T('Начало разговоров', 'Session starts'), line(T('Медианная длительность', 'Median duration'),
        shortTime(v.sessionSpan.median)) + chart(week(), [v.sessionDays], [T('Разговоры', 'Sessions')], true)) : ''))
}

function dnaPage() {
  const att = R.attention,
    rows = D.rows.filter(x => x.cat === 'person').sort((x, y) => y.s - x.s);
  const allInfo = Object.values(social()),
    sum = k => allInfo.reduce((x, v) => x + v[k], 0);
  const starts = [0, 1].map(i => allInfo.reduce((x, v) => x + v.starts[i], 0));
  const months = monthsInRange(),
    shares = [],
    retention = [],
    active = [];
  let prev;
  for (let m of months) {
    let peers = rows.filter(r => social()[r.c]?.months[m]),
      counts = peers.map(r => social()[r.c].months[m][1]).sort((a, b) => b - a),
      n = counts.reduce((x, y) => x + y, 0);
    let current = new Set(peers.map(r => r.c));
    shares.push(n ? 100 * counts.slice(0, 3).reduce((x, y) => x + y, 0) / n : null);
    retention.push(prev?.size ? 100 * [...prev].filter(c => current.has(c)).length / prev.size : null);
    active.push(peers.length);
    prev = current
  }
  return grid(metric(T('В день', 'Daily average'), fmt(D.total / D.days), 'activity') + metric(T('Активные дни', 'Active days'),
      pct(Object.keys(D.daily).length, D.days), 'calendar-days') + metric(T('Доля исходящих', 'Sent share'), pct(D.sent, D
      .total), 'arrow-up-right') + metric(T('Пик', 'Peak'), peak(D.hours) + ':00', 'clock-3'), 'metrics') +
    grid(panel(T('Концентрация исходящих', 'Sent message concentration'), [3, 5, 10].map((n, i) => line('Top ' + n, pct(att
          .shares[i], att.total ? 1 : 0))).join('') +
        line('HHI · 0–1', att.hhi == null ? '—' : att.hhi.toLocaleString(cfg.lang, {
          maximumFractionDigits: 3
        })) + '<p class="muted">' + T(
          'Распределение ваших сообщений по личным чатам. При равных долях индекс HHI равен 0, при одном получателе равен 1.',
          'Distribution of sent messages across private chats. The normalized HHI is 0 for equal shares and 1 for a single recipient.'
          ) + '</p>') +
      panel(T('Личные разговоры', 'Private sessions'), line(T('В среднем контактов в месяц', 'Mean contacts per month'), fmt(
        active.reduce((x, y) => x + y, 0) / months.length)) + line(T('Начали вы', 'Started by you'), pct(starts[1], starts[
        0] + starts[1])) + line(T('Средняя длительность', 'Mean duration'), sum('sessions') ? shortTime(Math.round(sum(
        'duration') / sum('sessions'))) : '—') + line(T('Ночные сообщения', 'Night messages'), fmt(sum('night'))) + btn(
        'setRules', T('Настроить интервалы', 'Adjust intervals'), 'settings-2')) +
      panel(T('Личные контакты по месяцам', 'Private contacts by month'), chart(months, [active], [title(2)], true)) +
      panel(T('Доля топ-3 / остались с прошлого месяца', 'Top 3 share / retained from prior month'), '<div class="choice">' +
        months.map((m, i) => line(monthName(m), [shares[i], retention[i]].map(x => x == null ? '—' : fmt(x) + '%').join(' / ')))
        .reverse().join('') + '</div>') +
      panel(T('Кому вы писали', 'Recipients'), '<div class="choice">' + rows.slice(0, 100).map(r =>
        '<div class="item between" data-id="' + r.c + '"><span class="ellipsis">' + esc(r.name) + '</span><b>' + pct(r.s, att
          .total) + '</b></div>').join('') + '</div>') + types())
}

function scoreLabels() {
  return T('Ритм|Стабильность|Инициатива|Возвращения|Динамика|Баланс сообщений|Стабильность ответов',
    'Rhythm|Stability|Initiative|Returns|Trend|Message balance|Reply consistency').split('|')
}
const indexTitle = () => T('Индекс активности общения', 'Messaging activity index');

function indexMethod(m) {
  const formula = T(
    'Взвешенное среднее доступных долей × 100. Пропуски и нулевые веса исключены. Веса задаёт пользователь. Это описательная шкала, а не вероятность.',
    'Weighted mean of available fractions × 100. Missing terms and zero weights are skipped. Weights are adjustable. This scale describes activity and does not estimate probability.'
    );
  const terms = T([
 'Среднее отношение меньшего интервала к большему при сравнении с медианой пауз между активными днями.',
 'Доля окон с сообщениями. Длина окна W — максимум из 30 дней и двух медианных пауз. Отсчёт от конца периода.',
 'Удвоенная меньшая доля начатых разговоров после паузы от ' + R.policy.breakHours + ' ч. Первое событие исключено.',
 'Доля завершённых длинных пауз среди завершённых и текущей. Порог — максимум из 30 дней и трёх медианных пауз.',
 'Активные дни за W / предыдущие W, максимум 1. Нужны два окна и ненулевой знаменатель.',
 'Удвоенная меньшая доля входящих и исходящих.',
 'Среднее (медиана + 1) / (P90 + 1) в секундах по сторонам с 10 ответами и более.'
 ], [
 'Mean smaller/larger ratio comparing each active-day gap with the median gap.',
 'Fraction of occupied windows counted back from the end. Window W is the larger of 30 days and twice the median gap.',
 'Twice the smaller share of starts after at least ' + R.policy.breakHours + ' hours. The first event is excluded.',
 'Fraction of completed long gaps including any current long gap in the denominator. Threshold is the larger of 30 days and three median gaps.',
 'Active days over W divided by the preceding W, capped at 1. Requires two windows and a nonzero denominator.',
 'Twice the smaller incoming or outgoing share.',
 'Mean (median + 1) / (P90 + 1) in seconds across sides with at least 10 replies.'
 ]);
  return '<details><summary>' + T('Методика и веса', 'Method and weights') + '</summary><p>' + formula + '</p>' +
    line(T('Активные дни', 'Active days'), m.active + ' / ' + D.days) +
    scoreLabels().map((name, i) => '<p><b>' + name + ' · ' + R.model.weights[i] + '</b> ' + terms[i] + '</p>').join('') +
    '<small>' + qualityLabel().slice(3) + '</small></details>'
}

function scorePanel() {
  if (!R.model.enabled) return '';
  const m = R.model.result;
  if (!m) return panel(indexTitle(), T(
    'Для расчёта нужны хотя бы шесть дней с сообщениями. Между первым и последним должно пройти не меньше 60 дней.',
    'The index needs at least six active days with 60 days or more between the first and last.'));
  return historyPanel(R.model.history || []) + grid(panel(indexTitle() + ' · ' + (m.score ?? '—') + ' / 100', T(
        'Индекс описывает ритм переписки в Telegram. По нему нельзя судить о близости или доверии.',
        'This experimental index describes messaging patterns. It cannot measure closeness or trust.') +
      scoreLabels().map((n, i) => line(n, m.values[i] == null ? '—' : Math.round(100 * m.values[i]) + '%')).join('') +
      indexMethod(m) + btn('modelEdit', T('Веса', 'Weights'))) +
    panel(T('Продолжительность паузы', 'How long might this gap last?'), line(T('Текущая и обычная пауза, дней',
        'Current and typical gap, days'), m.age + ' / ' + m.typical) +
      m.forecast.map(v => line(v.horizon + T(' дн.', ' days'), (v.estimate == null ? T('Нет надёжной оценки',
          'No reliable estimate') : v.estimate ? T('Пауза чаще продолжалась', 'Gaps usually continued') : T(
          'Переписка чаще возобновлялась', 'Messages usually resumed')) + ' · ' + v.hits + ' / ' + v.trials + ' · ' + v
        .baseline)).join('') +
      '<p class="muted">' + T(
        'Проверяем, продлится ли пауза ещё указанное число дней. В строке показаны верные прогнозы, число проверок и верные прогнозы по предыдущему периоду. Оценка доступна от 10 сопоставимых пауз и 10 проверок, если метод чаще прав, чем повтор прошлого периода. Пропуски снижают точность.',
        'Each row tests whether a gap lasted another 7, 30 or 90 days. The counts show correct predictions, trials and correct baseline predictions. Requires 10 matching gaps, 10 trials and more hits than the baseline. Incomplete data can distort results.'
        ) + '</p>'))
}

function dnaAction(x) {
  if (x === 'modelEdit') {
    modal(indexTitle(), check('enableModel', '1', T('Экспериментальная модель для личных чатов',
        'Experimental private chat model'), R.model.enabled) + scoreLabels().map((k, i) => '<label class="between">' + k +
        '<input id="weight' + i + '" type="number" min="0" max="100" value="' + R.model.weights[i] + '"></label>').join(''),
      btn('defaultModel', T('Сбросить веса', 'Reset weights')) + btn('saveModel', T('Сохранить', 'Save')));
    return true
  }
  if (x === 'defaultModel') {
    [20, 20, 15, 15, 10, 10, 10].forEach((w, i) => $('#weight' + i).value = w);
    return true
  }
  if (x === 'saveModel') {
    let model = {
      enabled: !!selected('enableModel').length,
      weights: scoreLabels().map((_, i) => Number($('#weight' + i).value))
    };
    $('dialog').close();
    msg('model', {
      model
    });
    return true
  }
  if (x === 'setRules') {
    let labels = {
      gap: T('Пауза в разговоре, мин', 'Session gap, min'),
      breakHours: T('Инициатива после паузы, ч', 'Initiation after, h'),
      nightStart: T('Начало ночи, ч', 'Night starts, h'),
      nightEnd: T('Конец ночи, ч', 'Night ends, h')
    };
    modal(T('Интервалы', 'Intervals'), Object.keys(labels).map(k => '<label class="between">' + labels[k] +
      '<input type="number" id="rule' + k + '" value="' + R.policy[k] + '"></label>').join(''), btn('applyRules', T(
      'Применить', 'Apply')));
    return true
  }
  if (x === 'applyRules') {
    let rules = Object.fromEntries(Object.keys(R.policy).map(k => [k, Number($('#rule' + k).value)]));
    if (rules.gap >= rules.breakHours * 60 || rules.nightStart === rules.nightEnd) {
      notify(T('Проверьте интервалы', 'Check intervals'));
      return true
    }
    $('dialog').close();
    msg('rules', {
      rules
    });
    return true
  }
  return false
}

function historyPanel(series) {
  if (!series.length) return '';
  const last = series.at(-1),
    prev = series.at(-2);
  const delta = prev ? last.score - prev.score : null;
  const signed = n => (n > 0 ? '+' : '') + n;
  const bars = series.map(x => '<div style="flex:1;min-width:6px;border-radius:4px 4px 0 0;background:var(--accent);height:' +
    Math.max(1, x.score) + '%" data-tip="' + esc(dateStr(x.date) + ' · ' + x.score + '/100') + '"></div>').join('');
  const rows = series.slice().reverse().map(x => line(dateStr(x.date), x.score + ' / 100')).join('');
  const changes = prev ? scoreLabels().map((n, i) => last.values[i] != null && prev.values[i] != null ? [n, Math.round((last
      .values[i] - prev.values[i]) * 100)] : null)
    .filter(v => v && v[1]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 3).map(([n, v]) => line(n, signed(v) + T(
      ' п. п.', ' pp'))).join('') : '';
  return panel(T('Динамика индекса', 'Index history') + (delta == null ? '' : ' · ' + signed(delta)),
    '<p class="muted">' + T(
      'Каждая точка учитывает переписку с начала периода и текущие веса. Последний месяц может быть неполным. Изменения рассчитаны относительно предыдущей точки.',
      'Each point uses messages since the start of the period and the current weights. Changes refer to the previous point. The final month may be incomplete.'
      ) + '</p>' +
    '<div style="display:flex;align-items:end;gap:3px;height:110px;overflow-x:auto">' + bars + '</div>' + changes +
    '<details><summary>' + T('По месяцам', 'Monthly values') + '</summary>' + rows + '</details>');
}
