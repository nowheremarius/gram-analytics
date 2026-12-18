'use strict';
let selectedPeers = [],
  socialView = 'compare',
  pastDay = '',
  raceTimer = null,
  raceAt = -1,
  raceMode = 'sum',
  raceSpeed = 1100,
  cardMode = 'annual',
  friend = '',
  orbitFilter = '',
  orbitScale = 1;
const extra = () => R.extra || {};
const social = () => extra().social || {};

const noPeers = () => '<p class="muted empty">' + T('За этот период нет личных диалогов.',
  'No private dialogs in this period.') + '</p>';
const emptyList = () => '<p class="muted">' + T('Нет совпадений за этот период.', 'No matches in this period.') + '</p>';
const pct = (x, y) => y ? fmt(100 * x / y) + '%' : '—';
const shortTime = s => s >= 3600 ? Math.floor(s / 3600) + T(' ч ', ' h ') + Math.floor(s % 3600 / 60) + T(' мин', ' min') : s >=
  60 ? Math.floor(s / 60) + T(' мин', ' min') : s + T(' с', ' s');
const pairTime = v => v.voiceKnown ? shortTime(Math.round(v.voices[1] / 1000)) + ' / ' + shortTime(Math.round(v.voices[0] /
  1000)) : '—';

function monthsInRange() {
  const arr = [];
  let d = new Date(D.lo.slice(0, 7) + '-01T12:00:00');
  while (iso(d).slice(0, 7) <= D.hi.slice(0, 7)) {
    arr.push(iso(d).slice(0, 7));
    d.setMonth(d.getMonth() + 1)
  }
  return arr
}

function tabs(current, values, prefix) {
  return '<div class="row xtabs">' + values.map(([id, n]) => btn(prefix + id, n, '', id === current ? 'on' : '')).join('') +
    '</div>'
}

function balance(r) {
  return `<div class="ratio" data-tip="${sent()} ${fmt(r.s)} · ${inc()} ${fmt(r.i)}"><div style="width:${r.s/r.n*100}%"></div></div><div class="between"><small>↑ ${pct(r.s,r.n)}</small><small>↓ ${pct(r.i,r.n)}</small></div>`
}

function socialDetail(r, v) {
  if (!v) return '';
  const m = monthsInRange(),
    series = m.map(k => v.months[k] || [0, 0]);
  return grid(panel(T('Динамика общения по месяцам', 'Monthly conversation'), chart(m, [series.map(p => p[1]), series.map(p =>
      p[0])], [sent(), inc()])) +
    panel(T('Кто начинает разговор', 'Conversation starters'), balance(r) + line(T('После паузы · вы / собеседник',
      'After pause · you / contact') + ' · ' + R.policy.breakHours + T(' ч', ' h'), v.starts[1] + v.starts[0] ? v.starts[
      1] + ' / ' + v.starts[0] : '—') + line(T('Ночь', 'Night') + ' · ' + R.policy.nightStart + ':00–' + R.policy.nightEnd +
      ':00', fmt(v.night)) + line(T('Голосовые · вы / собеседник', 'Voice · you / contact'), pairTime(v)) + line(T(
      'С известной длительностью', 'With known duration'), v.voiceKnown + ' / ' + v.voiceCount) + line(T(
      'Возвращений после 30 дней', 'Returns after 30 days'), v.returns)) +
    panel(T('Совместные рекорды', 'Shared records'), line(T('Сообщений за сутки', 'Messages in one day'), fmt(v.record) +
      ' · ' + dateStr(v.recordDay)) + line(T('Дней подряд', 'Consecutive days'), v.streak) + line(T('За один разговор',
      'In one session'), v.most ? fmt(v.most) + ' · ' + when(v.mostAt) : '—') + line(T('Самый долгий разговор',
      'Longest session'), v.sessions ? shortTime(v.longest) + ' · ' + when(v.longAt) : '—')) +
    panel(T('Серии сообщений', 'Conversation sessions'), line(T('Разговоров', 'Sessions'), v.sessions) + line(T(
      'Суммарная длительность', 'Combined span'), shortTime(v.duration)) + line(T('В среднем', 'Average'), v.sessions ?
      shortTime(Math.round(v.duration / v.sessions)) : '—') + '<p class="muted xnote">' + T(
      'Считаем от первого до последнего сообщения, если паузы не превышали ' + R.policy.gap +
      ' мин. Одиночные сообщения исключены.', 'First to last message with gaps up to ' + R.policy.gap +
      ' minutes. Single messages are excluded.') + '</p>'))
}

function comparisons(list) {
  selectedPeers = selectedPeers.filter(id => list.some(r => r.c === id));
  if (!selectedPeers.length) selectedPeers = list.slice(0, Math.min(3, list.length)).map(r => r.c);
  let chosen = selectedPeers.map(id => list.find(r => r.c === id)),
    rest = list.filter(r => !selectedPeers.includes(r.c));
  let controls = '<div class="actions xtabs">' + chosen.map(r => btn('drop-' + r.c, r.name, 'x')).join('') + (rest.length &&
    chosen.length < 4 ? '<select id="addPeer">' + opt('', T('+ Добавить контакт', '+ Add contact'), '') + rest.map(r => opt(r
      .c, r.name, '')).join('') + '</select>' : '') + '</div>';
  let m = monthsInRange(),
    sets = chosen.map(r => m.map(k => {
      let v = social()[r.c].months[k];
      return v ? v[0] + v[1] : 0
    }));
  let cards = chosen.map((r, j) => {
    const v = social()[r.c];
    return `<article><div class="item" data-id="${r.c}"><small>${j+1}</small>${avatar(r.c,r.name)}<b class="grow ellipsis">${esc(r.name)}</b>${icons['arrow-up-right']}</div><div class="metric">${fmt(r.n)}</div>${balance(r)}${line(sent()+' / '+inc(),fmt(r.s)+' / '+fmt(r.i))}${line(T('Начали вы','Started by you'),pct(v.starts[1],v.starts[0]+v.starts[1]))}${line(T('Ночью','At night'),fmt(v.night))}${line(T('Активных дней','Active days'),r.d)}${line(T('Серия дней','Day streak'),v.streak)}${line(T('Пик за сутки','Daily peak'),v.record)}${line(T('Дольше всего','Longest session'),v.sessions?shortTime(v.longest):'—')}${line(T('Голосовые ↑ / ↓','Voice ↑ / ↓'),pairTime(v))}</article>`
  }).join('');
  let comparison = chart(m, sets, chosen.map(r => r.name), true);
  return controls + grid(cards, 'compareCards') + panel(T('Активность по месяцам', 'Monthly activity'), comparison)
}

function relationships() {
  const list = people().filter(r => social()[r.c]);
  if (!list.length) return panel(title(9), noPeers());
  let controls = tabs(socialView, [['compare', T('Сравнить', 'Compare')], ['first', T('Инициатива', 'Initiators')], ['night', T(
    'Ночью', 'At night')], ['quiet', T('Без сообщений от 30 дней', 'No messages for 30+ days')], ['returns', T(
    'Возвращения', 'Returns')], ['voice', T('Голосовые', 'Voice')], ['sessions', T('Разговоры', 'Sessions')]], 'social-');
  let note = T('Показатели относятся к выбранному периоду. Откройте имя для подробностей.',
    'Metrics use the selected period. Select a name for details.');
  if (socialView === 'compare') return controls + comparisons(list) + '<p class="muted xnote">' + note + '</p>';
  let headings, columns, measure, eligible = v => true;
  switch (socialView) {
    case 'night':
      headings = [T('Ночью', 'Night'), T('Доля', 'Share'), total()];
      measure = v => v.night;
      eligible = v => v.night;
      columns = (v, r) => [fmt(v.night), pct(v.night, r.n), fmt(r.n)];
      note = T('С ' + R.policy.nightStart + ':00 до ' + R.policy.nightEnd + ':00 по местному времени.', '' + R.policy
        .nightStart + ':00 to ' + R.policy.nightEnd + ':00 local time.');
      break;
    case 'first':
      headings = [T('Вы', 'You'), T('Собеседник', 'Contact'), T('Ваша доля', 'Your share')];
      measure = v => v.starts[1] + v.starts[0];
      eligible = measure;
      columns = v => [fmt(v.starts[1]), fmt(v.starts[0]), pct(v.starts[1], measure(v))];
      note = T('Первое сообщение после паузы от ' + R.policy.breakHours + ' ч. Начало доступной истории исключено.',
        'First message after at least ' + R.policy.breakHours + ' h of silence. The first observed event is excluded.');
      break;
    case 'quiet':
      headings = [T('Последний контакт', 'Last event'), T('Дней тишины', 'Days silent'), total()];
      measure = (v, r) => r.n;
      eligible = (v, r) => v.silent >= 30 && r.n >= 20;
      columns = (v, r) => [when(r.last), v.silent, fmt(r.n)];
      note = T('От 20 сообщений и не менее 30 дней тишины к концу периода.',
        'At least 20 messages, then 30 or more days of silence at period end.');
      break;
    case 'returns':
      headings = [T('Вернулись', 'Returned'), T('Пауза, дней', 'Gap, days'), T('Возвращений', 'Returns')];
      measure = v => v.lastReturn;
      eligible = v => v.returns;
      columns = v => [when(v.lastReturn), v.pause, v.returns];
      note = T('Новый разговор после паузы от 30 суток.', 'A new conversation after at least 30 days.');
      break;
    case 'voice':
      headings = [sent(), inc(), T('Всего часов', 'Total hours'), T('Учтено', 'Known')];
      measure = v => v.voices[0] + v.voices[1];
      eligible = v => v.voiceCount;
      columns = v => [...([1, 0].map(i => v.voiceKnown ? shortTime(v.voices[i] / 1000) : '—')), v.voiceKnown ? (measure(v) /
        3600000).toFixed(2) : '—', v.voiceKnown + ' / ' + v.voiceCount];
      note = T('Только известная длительность. Часы указаны в десятичном формате.',
        'Known durations only. Hours are shown as decimals.');
      break;
    default:
      headings = [T('Разговоров', 'Sessions'), T('Сумма', 'Combined'), T('Среднее', 'Average'), T('Рекорд', 'Longest')];
      measure = v => v.duration;
      eligible = v => v.sessions;
      columns = v => [v.sessions, shortTime(v.duration), shortTime(Math.round(v.duration / v.sessions)), shortTime(v.longest)];
      note = T('От двух сообщений с интервалами до ' + R.policy.gap + ' мин. Это оценка по времени сообщений.',
        'At least two messages with gaps up to ' + R.policy.gap + ' minutes. Estimated from timestamps.')
  }
  const sorted = list.filter(r => eligible(social()[r.c], r)).sort((x, y) => measure(social()[y.c], y) - measure(social()[x.c],
    x));
  return controls + panel(note, sorted.length ?
    `<div class="scroll rankList"><table><thead><tr><th>#</th><th>${title(2)}</th>${headings.map(n=>'<th>'+esc(n)+'</th>').join('')}</tr></thead><tbody>${sorted.map((r,i)=>`<tr data-id="${r.c}"><td>${i+1}</td><td>${avatar(r.c,r.name)}${esc(r.name)}</td>${columns(social()[r.c],r).map(val=>'<td>'+esc(val)+'</td>').join('')}</tr>`).join('')}</tbody></table></div>` :
    emptyList())
}

function milestonesPanel() {
  let goals = extra().milestones || [];
  return panel(T('Рубежи исходящих сообщений', 'Sent milestones'), goals.length ? goals.map(([n, d, id, mid, name, t, k]) =>
    `<div class="item goal" data-jump="${id}" data-mid="${mid}"><b>${fmt(n)}</b>${avatar(id,name||id)}<div class="grow ellipsis">${esc(name||id)}<small>${dateStr(d)} · ${kind(k)}</small></div>${jump(id,mid)}</div>`
    ).join('') : emptyList())
}

function recordsPage() {
  let list = people().filter(r => social()[r.c]);
  const best = (name, key, format) => {
    let r = list.filter(r => social()[r.c][key] > 0).sort((a, b) => social()[b.c][key] - social()[a.c][key])[0];
    return r ?
      `<div class="item between" data-id="${r.c}">${avatar(r.c,r.name)}<div class="grow ellipsis"><small>${name}</small><br>${esc(r.name)}</div><b>${esc(format(social()[r.c]))}</b></div>` :
      ''
  };
  let top = D.rows[0],
    most = Object.entries(D.types).sort((a, b) => b[1].n - a[1].n)[0];
  return grid(metric(T('Пиковый месяц', 'Peak month'), monthName(peak(D.months)), 'calendar-days') + metric(T('Дней подряд',
        'Day streak'), D.streak, 'flame') + metric(T('Активных дней', 'Active days'), Object.keys(D.daily).length, 'check') +
      metric(T('Сообщений за день', 'Daily record'), fmt(sums()[peak(sums())]), 'trophy'), 'metrics') +
    grid(panel(T('Личные рекорды', 'Personal bests'), records() + line(T('Самый активный чат', 'Top chat'), top.name + ' · ' +
        fmt(top.n)) + line(T('Частый формат', 'Favorite format'), kind(most[0]) + ' · ' + fmt(most[1].n))) +
      panel(T('Совместные рекорды', 'Shared records'), (best(T('Дольше всего', 'Longest session'), 'longest', v => shortTime(v
          .longest)) + best(T('Сообщений за разговор', 'Messages per session'), 'most', v => fmt(v.most)) + best(T(
          'Дней подряд', 'Day streak'), 'streak', v => v.streak) + best(T('Суточный пик', 'Daily peak'), 'record', v => fmt(v
          .record) + ' · ' + dateStr(v.recordDay)) + best(T('Ночных сообщений', 'Night messages'), 'night', v => fmt(v
        .night))) || emptyList()) + milestonesPanel() +
      panel(T('Как читать показатели', 'Reading the numbers'), '<p class="muted">' + T(
        'Рубежи считаются с первого события выбранного периода. Для личных рекордов за всю историю выберите «Всё время». Пропуски в истории могут менять даты.',
        'Milestones start with the first recorded event in range. Select All time for lifetime results. Gaps may affect dates.'
        ) + '</p>'))
}

function timeline() {
  let ranks = extra().ranks || {},
    months = monthsInRange(),
    names = Object.fromEntries(people().map(r => [r.c, r.name])),
    out = {};
  Object.entries(D.daily).forEach(([d, v]) => out[d.slice(0, 7)] = (out[d.slice(0, 7)] || 0) + v[0]);
  return grid(panel(T('Вся активность', 'Activity timeline'), chart(months, [months.map(k => out[k] || 0), months.map(k => (D
      .months[k] || 0) - (out[k] || 0))], [sent(), inc()]), 'full') +
    panel(T('Лидеры каждого месяца', 'Monthly leaders'), '<div class="tracklist">' + months.slice().reverse().filter(k => D
      .months[k]).map(k =>
      `<details><summary><span>${monthName(k)}</span>${ranks[k]?.length?avatar(ranks[k][0][0],names[ranks[k][0][0]]):''}<span class="grow ellipsis">${esc(names[ranks[k]?.[0]?.[0]]||'—')}</span><small>${fmt(D.months[k])} · ${total()}</small></summary>${line(sent(),fmt(out[k]||0))}${line(inc(),fmt(D.months[k]-(out[k]||0)))}${(ranks[k]||[]).map(([id,n],i)=>`<div class="item" data-id="${id}"><small>#${i+1}</small>${avatar(id,names[id])}<span class="grow ellipsis">${esc(names[id])}</span><b>${fmt(n)}</b></div>`).join('')}</details>`
      ).join('') + '</div>') + milestonesPanel())
}

let frames = [],
  raceNames = {};

function stopRace() {
  clearInterval(raceTimer);
  raceTimer = null
}

function race() {
  let ranks = extra().ranks || {},
    acc = {};
  raceNames = Object.fromEntries(people().map(r => [r.c, r.name]));
  frames = monthsInRange().map(month => {
    const rows = ranks[month] || [];
    rows.forEach(([id, n]) => acc[id] = (acc[id] || 0) + n);
    let top = raceMode === 'sum' ? Object.entries(acc).sort((a, b) => b[1] - a[1]) : rows;
    return {
      month,
      top: top.slice(0, 10)
    }
  });
  if (!Object.keys(ranks).length) return panel(title(11), noPeers());
  if (raceAt < 0 || raceAt >= frames.length) raceAt = Math.max(0, frames.findIndex(f => f.top.length));
  return panel(T('Топ-10 личных диалогов', 'Top 10 conversations'), tabs(raceMode, [['sum', T('Накопительно', 'Cumulative')], [
      'month', T('За месяц', 'Monthly')]], 'mode-') +
    `<div class="between"><div id="monthLabel" class="metric"></div><div class="actions">${btn('raceFirst','','skip-back','',T('В начало','First'))}${btn('racePlay',T('Старт','Play'),'play','primary')}${btn('raceLast','','skip-forward','',T('В конец','Last'))}<select id="speed">${[2200,1100,550].map(v=>opt(v,1100/v+'×',raceSpeed)).join('')}</select></div></div><input id="seek" type="range" min="0" max="${frames.length-1}" value="${raceAt}"><div id="bars"></div>`
    )
}

function paintRace() {
  const box = $('#bars');
  if (!box) return;
  let {
    month,
    top
  } = frames[raceAt];
  $('#monthLabel').textContent = monthName(month);
  $('#seek').value = raceAt;
  if (frames.length === 1) {
    $('#seek').disabled = true;
    all('[data-act^="race"]').forEach(el => el.disabled = true)
  }
  $('#bars').style.height = Math.max(100, top.length * 43) + 'px';
  box.querySelectorAll('[data-id]').forEach(node => {
    if (!top.some(([k]) => k === node.dataset.id)) node.remove()
  });
  box.querySelector('p')?.remove();
  if (!top.length) box.innerHTML = emptyList();
  top.forEach(([id, n], i) => {
    let el = box.querySelector('[data-id="' + id + '"]');
    if (!el) {
      el = document.createElement('div');
      el.className = 'racer';
      el.dataset.id = id;
      el.innerHTML = '<small></small>' + avatar(id, raceNames[id]) +
        '<span class="ellipsis"></span><div class="track grow"><div></div></div><b></b>';
      box.append(el);
      el.offsetWidth
    }
    el.style.transform = 'translateY(' + 43 * i + 'px)';
    el.querySelector('small').textContent = i + 1;
    el.querySelector('.ellipsis').textContent = raceNames[id];
    el.querySelector('.track div').style.width = (n / top[0][1] * 100) + '%';
    el.querySelector('b').textContent = fmt(n)
  });
  const playing = raceTimer !== null;
  let b = $('[data-act=racePlay]');
  b.innerHTML = (playing ? icons.pause : icons.play) + (playing ? T('Пауза', 'Pause') : T('Старт', 'Play'))
}

function playRace() {
  if (raceTimer) stopRace();
  else if (frames.length > 1) {
    if (raceAt >= frames.length - 1) raceAt = 0;
    raceTimer = setInterval(() => {
      raceAt++;
      if (raceAt >= frames.length - 1) stopRace();
      paintRace()
    }, raceSpeed)
  }
  paintRace()
}

function galaxy() {
  if (!people().length) return panel(title(12), noPeers());
  return panel(T('Чем ближе к центру, тем больше сообщений', 'More messages place a contact closer to the center'),
    `<div class="between"><input id="orbitFind" placeholder="${T('Поиск по контактам','Search contacts')}" value="${esc(orbitFilter)}"><div class="actions"><small>${T('Масштаб','Zoom')}</small><input type="range" min="1" max="2.5" step=".1" value="${orbitScale}" id="orbitZoom"></div></div><div id="orbit" class="scroll"></div><div id="orbitFocus" class="between muted"></div>`
    )
}

function paintOrbit() {
  let root = $('#orbit');
  if (!root) return;
  let matched = people().filter(r => r.name.toLowerCase().includes(orbitFilter.toLowerCase())),
    list = matched.slice(0, 120),
    max = list[0]?.n || 1;
  if (!list.length) {
    root.innerHTML = emptyList();
    $('#orbitFocus').textContent = '';
    return
  }
  let nodes = [],
    labels = [];
  // Disjoint concentric bands keep equal-volume contacts selectable.
  const rings = [6, 18, 34, 56, 84, 120],
    radii = [72, 115, 152, 189, 226, 260];
  list.forEach((r, i) => {
    let band = rings.findIndex(n => i < n),
      base = band ? rings[band - 1] : 0,
      count = Math.min(list.length, rings[band]) - base;
    let angle = 2 * Math.PI * (i - base) / count + band * .43,
      sz = 6 + (band ? 7 : 10) * Math.sqrt(r.n / max);
    let x = 465 + 1.57 * radii[band] * Math.cos(angle),
      y = 280 + radii[band] * Math.sin(angle);
    let text = esc(r.name),
      tip = text + ' · ' + fmt(r.n);
    nodes.push(
      `<g data-id="${r.c}" data-tip="${tip}" tabindex="0" aria-label="${tip}"><line x1="465" y1="280" x2="${x}" y2="${y}" stroke="var(--fg)" opacity=".085"/><circle cx="${x}" cy="${y}" r="${sz}" fill="var(--fg)" opacity="${i<8?1:.56}"/><text x="${x}" y="${y+4}" text-anchor="middle" fill="var(--bg)" font-size="11">${sz>=10?esc(Array.from(r.name)[0]):''}</text>${photoURL(r.c)?`<image href="${photoURL(r.c)}" x="${x-sz}" y="${y-sz}" width="${2*sz}" height="${2*sz}" style="clip-path:circle(50%)" preserveAspectRatio="xMidYMid slice"/>`:''}</g>`
      );
    if (i < 6 && !labels.some(l => Math.abs(l.x - x) < 108 && Math.abs(l.y - y) < 30)) labels.push({
      x,
      y,
      sz,
      name: r.name
    })
  });
  root.innerHTML =
    `<svg viewBox="0 0 930 565" style="width:${orbitScale*100}%;height:auto;min-width:540px">${radii.map(r=>`<ellipse cx="465" cy="280" rx="${r*1.57}" ry="${r}" fill="none" stroke="var(--active)" stroke-dasharray="3 5"/>`).join('')}${nodes.join('')}${labels.map(l=>`<text x="${l.x}" y="${l.y+l.sz+16}" fill="var(--fg)" text-anchor="middle" font-size="12" stroke="var(--panel)" stroke-width="4" paint-order="stroke">${esc(Array.from(l.name).slice(0,12).join(''))}</text>`).join('')}<circle cx="465" cy="280" r="32" fill="var(--card)" stroke="var(--fg)"/><text x="465" y="285" text-anchor="middle" fill="var(--fg)" font-size="13">${T('Вы','You')}</text></svg>`;
  $('#orbitFocus').textContent = T('Показано ', 'Showing ') + list.length + ' / ' + matched.length + ' · ' + T(
    'Нажмите на точку, чтобы открыть диалог в аналитике.', 'Select a point for conversation details.')
}

function rewindControls() {
  return `<article class="between xtabs"><div><b>Telegram Rewind</b><p class="muted">${T('С первого события по выбранный день включительно','From the first recorded event through this date')}</p></div><div class="actions">${btn('yearAgo',T('Год назад','A year ago'))+btn('todayRewind',T('Сегодня','Today'))}<input id="pastDate"  type="date" min="2013-01-01" max="${ago(0)}" value="${pastDay||ago(0)}">${btn('rewindGo',T('Показать','Show'),'rewind','primary')}</div></article>`
}

function reportMenu() {
  return '<div class="between">' + tabs(cardMode, [['annual', 'Telegram Wrapped'], ['period', T('За период', 'By date')], [
      'friend', 'Friendship Wrapped'], ['pass', 'Telegram Passport']], 'card-') +
    '<label><input id="maskNames" type="checkbox" ' + (privateReport ? 'checked' : '') + '>' + T('Скрыть имена', 'Hide names') +
    '</label></div>'
}

function showcase() {
  const contacts = people();
  if (cardMode === 'friend') {
    if (!contacts.length) return panel('Friendship Wrapped', noPeers());
    if (!contacts.some(r => r.c === friend)) friend = contacts[0].c;
  }
  const picker = cardMode === 'friend' ?
    `<div class="row center xtabs"><select id="friend">${contacts.map(r=>opt(r.c,reportName(r),friend)).join('')}</select></div>` :
    '';
  let prev = cardMode === 'pass' ? '' : btn('prev', '', 'chevron-left', '', T('Назад', 'Back')),
    next = cardMode === 'pass' ? '' : btn('next', '', 'chevron-right', '', T('Далее', 'Next'));
  return '<div class="actions">' + btn('makeReport', T('Конструктор отчётов', 'Report builder'), 'chart-column') + '</div>' +
    picker +
    `<canvas width="1000" height="970"></canvas><div class="row center">${prev+'<select id="cardSize">'+['1:1','4:5','9:16','16:9'].map(x=>opt(x,x,cardSize)).join('')+'</select>'+btn('png','PNG','download')+btn('pdf','PDF','download')+(cardMode==='pass'?'':btn('buildPdf',T('Собрать PDF','Build PDF')))+next}</div>`
}

function newCard() {
  let ctx = $('canvas').getContext('2d');

  function textAt(v, x, y, z, width = 870, col = '#f2f2f2') {
    drawText(ctx, v, x, y, z, width, col, z === 64 ? 2 : 1)
  }
  const sub = (v, x, y, w) => textAt(v, x, y, 25, w, '#adadad');
  ctx.fillStyle = '#111';
  ctx.fillRect(0, 0, 1000, 970);
  ctx.strokeStyle = '#373737';
  ctx.lineWidth = 2;
  ctx.strokeRect(35, 35, 930, 900);
  textAt('Gram Analytics', 77, 106, 29);
  sub(cardMode === 'pass' ? 'TELEGRAM PASSPORT' : 'FRIENDSHIP WRAPPED   /   ' + year, 522, 106, 400);
  if (cardMode === 'pass') {
    sub(dateStr(D.lo) + '  —  ' + dateStr(D.hi), 77, 205);
    textAt(fmt(D.total), 72, 350, 123);
    sub(T('СООБЩЕНИЙ', 'MESSAGES'), 77, 400);
    let facts = [[sent(), D.sent], [inc(), D.total - D.sent], [title(2), D.people], [title(3), D.rows.length], [T(
      'Активных дней', 'Active days'), Object.keys(D.daily).length], [T('Серия дней', 'Day streak'), D.streak]];
    facts.forEach(([k, n], i) => {
      let x = 77 + i % 3 * 295,
        y = 542 + Math.floor(i / 3) * 162;
      sub(k, x, y, 260);
      textAt(fmt(n), x, y + 65, 49, 260)
    });
    sub(T('Час пик', 'Peak hour') + '   ' + peak(D.hours) + ':00    /    ' + T('Лучший день', 'Peak day') + '   ' + dateStr(
      peak(sums())), 77, 878, 840);
    return
  }
  let r = people().find(v => v.c === friend),
    v = social()[friend],
    values = Array.from({
      length: 12
    }, (_, i) => v.months[year + '-' + String(i + 1).padStart(2, '0')] || [0, 0]).map(b => b[0] + b[1]);
  const cards = [[T('Сообщений между вами', 'Messages together'), fmt(r.n)], [sent() + '  /  ' + inc(), fmt(r.s) + '  /  ' +
    fmt(r.i)], [T('Рекорд за сутки', 'Daily record'), fmt(v.record) + '  ·  ' + dateStr(v.recordDay)], [T('Дней подряд',
    'Day streak'), v.streak], [T('Ночных сообщений', 'Night messages'), fmt(v.night)]];
  if (v.sessions) cards.push([T('Самый долгий разговор', 'Longest session'), shortTime(v.longest)]);
  if (v.starts[0] + v.starts[1]) cards.push([T('Начинали вы / собеседник', 'Started by you / contact'), v.starts[1] + v.starts[
    0] ? v.starts[1] + ' / ' + v.starts[0] : '—']);
  if (v.voiceKnown) cards.push([T('Длительность голосовых', 'Total voice message duration'), shortTime((v.voices[0] + v.voices[
    1]) / 1000)]);
  cards.push([title(5), fmt(r.m)], [T('Разговоры', 'Sessions'), fmt(v.sessions)]);
  if (v.responses[1]) cards.push([T('Медианное время вашего ответа', 'Your median reply time'), shortTime(v.responses[1]
    .median)]);
  reportLabels = cards.map(x => x[0]);
  slide = (slide + cards.length) % cards.length;
  let [key, value] = cards[slide];
  textAt(reportName(r), 76, 254, 64, 845);
  sub(key, 77, 376, 840);
  textAt(value, 76, 514, 98, 845);
  values.forEach((n, i) => {
    ctx.fillStyle = n === Math.max(...values) ? '#fff' : '#666';
    ctx.fillRect(78 + i * 71, 800, 53, -Math.max(3, 180 * n / Math.max(...values)))
  });
  sub((slide + 1) + ' / ' + cards.length, 77, 888);
  sub(T('По данным клиента', 'Recorded activity'), 560, 888, 340)
}

function newActions(action) {
  if (action.startsWith('social-')) {
    socialView = action.slice(7);
    render();
    return true
  }
  if (action.startsWith('drop-')) {
    if (selectedPeers.length > 1) {
      selectedPeers = selectedPeers.filter(k => k !== action.slice(5));
      render()
    } else notify(T('Сначала добавьте другой контакт', 'Add another contact first'));
    return true
  }
  if (action.startsWith('mode-')) {
    stopRace();
    raceMode = action.slice(5);
    render();
    return true
  }
  if (action.startsWith('card-')) {
    cardMode = action.slice(5);
    slide = 0;
    load();
    return true
  }
  if (action === 'racePlay') {
    playRace();
    return true
  }
  if (action === 'raceFirst' || action === 'raceLast') {
    stopRace();
    raceAt = action === 'raceFirst' ? 0 : frames.length - 1;
    paintRace();
    return true
  }
  if (action === 'rewindGo') {
    const v = $('#pastDate').value;
    if (v && v <= ago(0) && v >= '2013-01-01') {
      pastDay = v;
      load()
    } else notify(T('Проверьте дату', 'Check the date'));
    return true
  }
  return false
}
document.addEventListener('change', e => {
  let {
    id,
    value
  } = e.target;
  if (id === 'addPeer' && value) {
    selectedPeers.push(value);
    render()
  }
  if (id === 'friend') {
    friend = value;
    slide = 0;
    newCard()
  }
  if (id === 'speed') {
    raceSpeed = Number(value);
    if (raceTimer) {
      stopRace();
      playRace()
    }
  }
});
document.addEventListener('input', e => {
  let {
    id,
    value
  } = e.target;
  if (id === 'seek') {
    stopRace();
    raceAt = Number(value);
    paintRace()
  }
  if (id === 'orbitZoom') {
    orbitScale = Number(value);
    paintOrbit()
  }
  if (id === 'orbitFind') {
    orbitFilter = value;
    paintOrbit()
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.matches('#orbit g[data-id]')) {
    c = e.target.dataset.id;
    load()
  }
});
