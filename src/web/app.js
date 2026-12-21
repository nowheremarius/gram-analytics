'use strict';
// On the initial blank Windows document the native document-created script
// may not have run. Use the same WebView2 message envelope in this panel.
if (!window.exd && location.href === 'about:blank' && window.chrome?.webview) {
  const listeners = [];
  window.exd = {
    send: data => window.chrome.webview.postMessage(JSON.stringify({
      event: 'message',
      data
    })),
    onMessage: fn => listeners.push(fn),
    _deliver: data => listeners.forEach(fn => fn(data))
  };
}
const $ = q => document.querySelector(q),
  all = q => [...document.querySelectorAll(q)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, k => ({
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;'
} [k]));
const pages =
  'Overview Messages Contacts Chats Activity Media Insights Reports Settings Relationships Timeline Race Galaxy Records Rewind Diagnostics Calendar Goals DNA Compare Pulse Museum'
  .split(' ');
const navIcons =
  'layout-dashboard messages-square users panels-top-left activity images lightbulb chart-no-axes-combined settings-2 heart-handshake calendar-range chart-bar orbit trophy rewind database calendar-days trophy activity chart-no-axes-combined activity history'
  .split(' ');
let cfg = {
    lang: 'ru'
  },
  page = 0,
  a = 0,
  period = 'all',
  year = new Date().getFullYear(),
  from = '',
  until = '',
  c = '',
  D, R, seq = 0,
  slide = 0,
  sort = 'n',
  desc = true,
  filter = '',
  find = '',
  choices = [],
  source = '',
  timer;
const T = (ru, en) => cfg.lang === 'ru' ? ru : en,
  fmt = x => x == null ? '—' : localFormat('number', {
    maximumFractionDigits: 1
  }).format(x);
const title = i => T(['Обзор', 'Сообщения', 'Контакты', 'Чаты', 'Активность', 'Медиа', 'Наблюдения', 'Отчёты', 'Настройки',
  'Общение', 'Хронология', 'Рейтинг в динамике', 'Карта связей', 'Рекорды', 'Воспоминания', 'Диагностика', 'Календарь',
  'Цели', 'Стиль общения', 'Сравнение', 'Сейчас', 'Музей'][i], ({
  11: 'Rankings',
  12: 'Contact map',
  18: 'Messaging patterns',
  19: 'Compare periods',
  20: 'Now'
})[i] || pages[i]);

function pluralChat(n) {
  if (cfg.lang !== 'ru') return n === 1 ? 'chat' : 'chats';
  const u = n % 10;
  return n % 100 >= 11 && n % 100 <= 14 ? 'чатов' : u === 1 ? 'чат' : u >= 2 && u <= 4 ? 'чата' : 'чатов'
}
const kind = k => T(({
  text: 'Текст',
  photo: 'Фото',
  video: 'Видео',
  voice: 'Голосовые',
  round: 'Видеосообщения',
  document: 'Документы',
  sticker: 'Стикеры',
  audio: 'Аудио',
  gif: 'GIF',
  other: 'Другое',
  person: 'Личные',
  group: 'Группы',
  channel: 'Каналы',
  bot: 'Боты',
  saved: 'Избранное'
})[k] || k, ({
  person: 'Private',
  group: 'Groups',
  channel: 'Channels',
  bot: 'Bots',
  saved: 'Saved',
  round: 'Video notes',
  gif: 'GIF'
})[k] || k[0].toUpperCase() + k.slice(1));
const sent = () => T('Отправлено', 'Sent'),
  inc = () => T('Получено', 'Received'),
  total = () => T('Всего', 'Total'),
  week = () => T('Пн Вт Ср Чт Пт Сб Вс', 'Mon Tue Wed Thu Fri Sat Sun').split(' ');

function iso(d) {
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-')
}

function ago(n) {
  let d = new Date();
  d.setDate(d.getDate() - n);
  return iso(d)
}

function dates() {
  if (page === 20) return {
    lo: ago(new Date().getDay() === 0 ? 6 : new Date().getDay() - 1),
    hi: ago(0)
  };
  if (page === 17) return {
    lo: '',
    hi: ago(0)
  };
  if (page === 14) return {
    lo: '',
    hi: pastDay || ago(0)
  };
  if (page === 7 && ['annual', 'friend'].includes(cardMode)) return {
    lo: year + '-01-01',
    hi: year + '-12-31'
  };
  if (period === 'custom') return {
    lo: from,
    hi: until
  };
  return {
    lo: period === 'all' ? '' : ago(period === 'y' ? 1 : Number(period) - 1),
    hi: ago(period === 'y' ? 1 : 0)
  }
}

function dateStr(d) {
  return localFormat('day', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  }).format(new Date(d + 'T12:00:00'))
}
const when = t => localFormat('time', {
  dateStyle: 'medium',
  timeStyle: 'short'
}).format(new Date(t * 1000));
const btn = (action, text = '', icon = '', cls = '', tip = '') =>
  `<button data-act="${action}" class="${cls}" title="${esc(tip||text)}">${icons[icon]||''}${esc(text)}</button>`;
const opt = (v, text, cur) => `<option value="${esc(v)}" ${String(cur)===String(v)?'selected':''}>${esc(text)}</option>`;
const panel = (name, body, cls = '') => `<article class="${cls}"><h2>${esc(name)}</h2>${body}</article>`;
const grid = (html, cls = '') => `<div class="grid ${cls}">${html}</div>`;
const line = (name, value) => `<div class="item between"><span class="muted">${esc(name)}</span><b>${esc(value)}</b></div>`;
let privacy = false;
const msg = (op, rest = {}) => exd.send({
  op,
  a,
  private: privacy,
  group: groupFilter(),
  scope: effectiveScope(),
  ...dates(),
  ...rest
});

function notify(text) {
  clearTimeout(timer);
  $('#toast').hidden = false;
  $('#toast').textContent = text;
  timer = setTimeout(() => $('#toast').hidden = true, 9500)
}

function modal(name, body, buttons = '') {
  $('dialog').innerHTML =
    `<div class="stack"><div class="between"><h3>${esc(name)}</h3>${btn('close','','x','',T('Закрыть','Close'))}</div>${body}<div class="actions">${buttons}</div></div>`;
  $('dialog').showModal()
}

function wait(cancel = true) {
  modal(T('Обработка…', 'Processing…'), '<div id="progress">…</div>', cancel ? btn('cancel', T('Отменить', 'Cancel')) : '')
}
let photoOwner = null,
  photos = new Map(),
  availablePhotos = new Set(),
  lastWanted = '';

let portraitObserver=null;
const portraitNodes=new Set();
const portraitSelector='[data-photo],#orbit g[data-id]';
function watchPortraits(){
  if(!portraitObserver && typeof IntersectionObserver!=='undefined'){
    portraitObserver=new IntersectionObserver(queuePortraits,{rootMargin:'96px 0px'})
  }
  for(const el of portraitNodes)if(!el.isConnected){portraitObserver?.unobserve(el);portraitNodes.delete(el)}
  document.querySelectorAll(portraitSelector).forEach(el=>{
    if(!portraitNodes.has(el)){portraitNodes.add(el);portraitObserver?.observe(el)}
  });queuePortraits()
}
const portraitMutations=new MutationObserver(events=>{
  if(events.some(e=>[...e.addedNodes,...e.removedNodes].some(n=>n.nodeType===1&&(n.matches(portraitSelector)||n.querySelector(portraitSelector)))))watchPortraits()
});
portraitMutations.observe(document.body,{childList:true,subtree:true});
function visiblePortraits() {
  if (privacy || !a || document.hidden || (R?.a && R.a!==a)) return;
  const modal=$('dialog[open]'), near=[], seen=new Set(), shown=[];
  for (const el of portraitNodes) {
    if(!el.isConnected || (modal && !modal.contains(el)))continue;
    const id=el.dataset.photo||el.dataset.id;
    if(photos.has(id)||seen.has(id))continue;
    const r=el.getBoundingClientRect();
    if(!r.width||!r.height)continue;
    let top=0,bottom=innerHeight,left=0,right=innerWidth;
    for(let node=el.parentElement;node&&node!==document.body;node=node.parentElement){
      const style=getComputedStyle(node);
      if(/auto|scroll|hidden|clip/.test(style.overflowY)){const b=node.getBoundingClientRect();top=Math.max(top,b.top);bottom=Math.min(bottom,b.bottom)}
      if(/auto|scroll|hidden|clip/.test(style.overflowX)){const b=node.getBoundingClientRect();left=Math.max(left,b.left);right=Math.min(right,b.right)}
    }
    if(r.right<=left||r.left>=right||r.bottom<top-96||r.top>bottom+96)continue;
    (r.bottom>top&&r.top<bottom?shown:near).push(id);seen.add(id);
    if(shown.length>=20)break
  }
  const codes=shown.concat(near.slice(0,4)).slice(0,24),key=a+':'+codes.join(',');
  if(lastWanted!==key){lastWanted=key;exd.send({op:'visiblePhotos',a,private:privacy,codes})}
}

function photoURL(id) {
  return !privacy && photoOwner === a && photos.has(id) ? 'data:image/jpeg;base64,' + photos.get(id) : ''
}

function avatar(id, name) {
  if (privacy) return '';
  let fallback = /^[ugc]\d+$/.test(name) ? name.slice(-2) : Array.from(name || '#')[0];
  let url = photoURL(id);
  return `<span class="avatar portrait" aria-hidden="true" data-photo="${esc(id)}">${esc(fallback)}${url?`<img loading="lazy" alt="" src="${url}">`:''}</span>`
}
document.addEventListener('error', e => {
  if (e.target.matches?.('.portrait img')) e.target.remove()
}, true);

function applyPhotos() {
  all('[data-photo]').forEach(el => {
    const url = photoURL(el.dataset.photo);
    const old = el.querySelector('img');
    if (old && old.getAttribute('src') === url) return;
    old?.remove();
    if (url) {
      let img = new Image();
      img.loading = 'lazy';
      img.alt = '';
      img.src = url;
      el.append(img)
    }
  });
  if ($('#orbit')) paintOrbit();
  queuePortraits()
}

function reset() {
  reportRunKey='';
  raceAt = -1;
  orbitFilter = '';
  c = '';
  filter = find = '';
  sort = page === 5 ? 'm' : 'n';
  desc = true;
  slide = 0
}

function effectiveScope() {
  return [2, 9, 11, 12].includes(page) || page === 7 && cardMode === 'friend' ? 'person' : [8, 17].includes(page) ? '' : scope
}

function shell() {
  document.documentElement.className = cfg.theme;
  document.documentElement.lang = cfg.lang;
  applySkin(skin);
  $('.brand').title = T('Свернуть или развернуть меню', 'Toggle sidebar');
  $('.logo').innerHTML = icons['chart-column'];
  $('#navFind').placeholder = T('Найти раздел', 'Find page');
  $('#navFind').setAttribute('aria-label', $('#navFind').placeholder);
  paintNav();
  $('.foot').innerHTML = icons.database + '<div>' + T('Локальные данные', 'Local data') + '<small>' + (cfg.pause ? T(
    'Сбор приостановлен', 'Collection paused') : T('Сбор включён', 'Collection enabled')) + '</small></div>';
  const periods = [['1', T('Сегодня', 'Today')], ['y', T('Вчера', 'Yesterday')], ...[7, 14, 30, 90, 180, 365].map(n => [n, n ===
    365 ? T('Год', 'Year') : n + T(' дней', ' days')]), ['all', T('Всё время', 'All time')], ['custom', T('Выбрать даты',
    'Custom dates')]];
  const header =
    `<div class="row">${btn('basic',R.basic?T('Базовый','Basic'):T('Расширенный','Advanced'),'',R.basic?'on':'',T('Переключить меню','Switch menu'))+btn('privacy','',privacy?'eye-off':'eye',privacy?'on':'',T('Режим приватности','Privacy mode'))+btn('commands','','search','','Ctrl + K')+btn('inbox','','bell',R.inbox?.unread?'on':'',T('Уведомления','Notifications'))+btn('help','','circle-help','','F1')}<select id="account">${R.accounts.map((id,i)=>opt(id,T('Аккаунт ','Account ')+(privacy?i+1:id),a)).join('')||opt('',T('Нет аккаунта','No account'),0)}</select></div>
 <div class="actions">${groupPicker()}${!c&&![2,8,9,11,12,17].includes(page)&&!(page===7&&cardMode==='friend')?scopeMenu():''}${icons['calendar-days']}${page===20?T('Эта неделя','This week'):page===17?T('Всё время','All time'):page===14?dateStr(pastDay||ago(0)):page===7&&['annual','friend'].includes(cardMode)?'<select id="year">'+Array.from({length:new Date().getFullYear()-2012},(_,i)=>opt(new Date().getFullYear()-i,new Date().getFullYear()-i,year)).join('')+'</select>':'<select id="period">'+periods.map(([v,n])=>opt(v,n,period)).join('')+'</select>'}
 ${period==='custom'&&![17,20].includes(page)&&(page!==7||['pass','period'].includes(cardMode))&&page!==14?btn('dates','','settings-2','',T('Даты','Dates')):''}${btn('refresh','','refresh-cw','',T('Обновить','Refresh'))}${btn('export',T('Экспорт','Export'),'download','primary')}</div>`;
  const bar = $('header');
  if (bar.lastMarkup !== header) {
    bar.innerHTML = header;
    bar.lastMarkup = header
  }
}
const change = (v, p) => p ? ((v > p ? '+' : '') + fmt(100 * (v - p) / p) + '%') : '—';

function metric(name, value, icon, delta = '', small = false) {
  return `<article><div class="between muted">${esc(name)}${icons[icon]||''}</div><div class="metric ${small?'sm':''}">${esc(value)}</div>${delta&&delta!=='—'?'<span class="badge">'+esc(delta)+'</span> <small>'+T('к прошлому периоду','vs. previous period')+'</small>':''}</article>`
}
const peak = obj => Object.keys(obj).reduce((x, y) => Number(obj[y]) > Number(obj[x]) ? y : x, Object.keys(obj)[0]);
const sums = () => Object.fromEntries(Object.entries(D.daily).map(([k, v]) => [k, v[0] + v[1]]));

function records() {
  let days = sums(),
    top = peak(days),
    h = peak(D.hours),
    out = Object.fromEntries(Object.entries(D.daily).map(([k, v]) => [k, v[0]]));
  return line(T('Самый активный день', 'Busiest day'), dateStr(top) + ' · ' + fmt(days[top])) + line(T('Самый активный час',
      'Busiest hour'), h + ':00 · ' + fmt(D.hours[h])) +
    line(T('Больше всего исходящих', 'Most messages sent'), dateStr(peak(out)) + ' · ' + fmt(out[peak(out)])) + line(T(
      'Серия дней', 'Day streak'), fmt(D.streak))
}

function dateList(lo, hi) {
  let d = new Date(lo + 'T12:00:00'),
    r = [];
  while (iso(d) <= hi) {
    r.push(iso(d));
    d.setDate(d.getDate() + 1)
  }
  return r
}

function daily(bars = false) {
  let keys = dateList(D.lo, D.hi),
    s = keys.map(k => D.daily[k]?.[0] || 0),
    i = keys.map(k => D.daily[k]?.[1] || 0);
  const sets = bars ? [s.map((v, j) => v + i[j])] : [s, i];
  const names = bars ? [total()] : [sent(), inc()];
  const body = chart(keys, sets, names, bars, true);
  return panel(bars ? T('Объём сообщений', 'Message volume') : T('Динамика сообщений', 'Message trends'), body)
}

function hours() {
  return panel(T('По часам', 'Hourly activity'), chart(D.hours.map((_, i) => i + ':00'), [D.hours], [total()], true))
}

function types() {
  return panel(T('Форматы сообщений', 'Message types'), Object.entries(D.types).sort((a, b) => b[1].n - a[1].n).map(([k, v]) =>
    `<div class="item" data-tip="${sent()} ${fmt(v.s)} · ${inc()} ${fmt(v.i)}"><div class="grow"><div class="between"><span>${kind(k)}</span><b>${fmt(v.n)} <small> · ${fmt(v.n/D.total*100)}%</small></b></div><div class="track"><div style="width:${v.n/D.total*100}%"></div></div></div></div>`
    ).join(''))
}

function people() {
  return D.rows.filter(r => r.cat === 'person')
}

function topList(person) {
  return panel(T('Топ-5 · ', 'Top 5 · ') + title(person ? 2 : 3), (person ? people() : D.rows).slice(0, 5).map((r, i) =>
    `<div class="item" data-id="${r.c}"><small>0${i+1}</small>${avatar(r.c,r.name)}<div class="grow ellipsis">${esc(r.name)}</div><b>${fmt(r.n)}</b>${jump(r.c)}</div>`
    ).join('') || '—')
}

function heat() {
  let max = Math.max(...D.heat.flat(), 1),
    days = dateList(D.lo, D.hi).slice(-365),
    values = sums(),
    peakDay = Math.max(1, ...days.map(k => values[k] || 0));
  const tile = (key, v, m) =>
    `<button class="tile" ${/^\d{4}-/.test(key)?'data-act="calDay'+key+'"':'disabled'} aria-label="${displayDate(key)} · ${fmt(v)}" data-tip="${displayDate(key)} · ${fmt(v)}" style="--heat:${v?Math.round(15+85*Math.sqrt(v/m)):0}%"></button>`;
  let cells = D.heat.map((row, i) => '<small>' + week()[i] + '</small>' + row.map((v, h) => tile(week()[i] + ' ' + h + ':00', v,
    max)).join('')).join('');
  let pad = (new Date(days[0] + 'T12:00:00').getDay() + 6) % 7;
  return panel(T('Ритм недели', 'Weekly rhythm'),
      `<div class="scroll"><div class="heat"><span></span>${D.hours.map((_,i)=>'<small>'+(i%3?'':i)+'</small>').join('')}${cells}</div></div><small>${T("От пустых ячеек до пика","Empty cells to peak")} · 0 – ${fmt(max)}</small>`,
      'full') +
    panel(T('Календарь', 'Calendar') + ' · ' + dateStr(days[0]) + ' — ' + dateStr(D.hi),
      `<div class="scroll"><div class="calendar" style="grid-template-columns:repeat(${Math.max(53,Math.ceil((days.length+pad)/7))},1fr)">${'<div></div>'.repeat(pad)}${days.map(k=>tile(k,values[k]||0,peakDay)).join('')}</div></div>`,
      'full')
}

function messages() {
  let t = D.types.text;
  return metrics() + grid(daily() + panel(T('Текст и действия', 'Text and actions'), line(T('Написано символов',
    'Characters written'), fmt(D.chars)) + line(T('Написано слов', 'Words written'), fmt(D.words)) + line(T(
    'Средняя длина текста', 'Mean text length'), t ? fmt(t.length / t.n) : '—') + line(T('Ответы', 'Replies'), fmt(D
    .reply)) + line(T('Пересылки', 'Forwards'), fmt(D.fwd)) + line(T('Изменённые сообщения', 'Edited messages'), fmt(D
    .edit))), 'split') + grid(types() + panel(T('Рекорды', 'Records'), records()))
}

function detail() {
  let r = D.rows[0];
  return metrics() + socialDetail(r, social()[r.c]) + grid(daily() + panel(T('В выбранном периоде', 'Within period'), line(T(
      'Первое событие', 'First observed'), when(r.first)) + line(T('Последнее событие', 'Last observed'), when(r.last)) +
    line(T('Доля исходящих', 'Sent share'), fmt(100 * r.s / r.n) + '%') + records()), 'split') + grid(types() + hours() +
    heat())
}

function table() {
  let heads = [['', '#'], ['name', title(page === 2 ? 2 : 3)], ['s', sent()], ['i', inc()], ['n', total()], ['share', '%'], [
    'm', title(5)], ['d', T('Дни', 'Days')], ['last', T('Последнее', 'Latest')], ['delta', 'Δ']];
  let actions =
    `<div class="actions"><input id="find" placeholder="${T('Поиск','Search')}" value="${esc(find)}"><select id="sort">${heads.slice(1).map(([v,n])=>opt(v,n,sort)).join('')}</select><select id="filter">${opt('',T('Все','All'),filter)}${(page===2?[['both',T('Взаимные','Two-way')],['one',T('В одну сторону','One-way chats')]]:[...['person','group','channel','saved','bot'].map(k=>[k,kind(k)]),...(Array.isArray(R.archived)?[['archive',T('Архив','Archive')]]:[]),['pinned',T('Закреплённые','Pinned')],['both',T('Взаимные личные','Two-way private')],['one',T('Односторонние личные','One-way private')]]).map(([v,n])=>opt(v,n,filter)).join('')}</select></div>`;
  return panel(page === 2 ? T('Личные диалоги', 'Private conversations') : title(3), actions +
    `<div class="table"><table><thead><tr>${heads.map(([v,n])=>`<th data-sort="${v}">${n}${sort===v?(desc?' ↓':' ↑'):''}</th>`).join('')}</tr></thead><tbody></tbody></table></div>`,
    'full')
}

function rows() {
  const box = $('.table');
  let data = (page === 2 ? people() : D.rows).filter(r => r.name.toLowerCase().includes(find.toLowerCase()) && (!filter || (
    filter === 'both' ? r.cat==='person' && r.s && r.i : filter === 'one' ? r.cat==='person' && (!r.s || !r.i) : filter==='pinned' ? R.pins?.includes(r.c) : filter==='archive' ? R.archived?.includes(r.c) : r.cat === filter)));
  const key = r => sort === 'share' ? r.n : sort === 'delta' ? (r.prev ? r.n / r.prev[0] : -1) : r[sort];
  data.sort((a, b) => (desc ? -1 : 1) * (sort === 'name' ? key(a).localeCompare(key(b)) : key(a) - key(b)));
  const render = () => {
    if (!box.isConnected) return;
    const rowHeight = ({
      dense: 38,
      large: 54
    })[skin.size] || 46;
    let i = Math.max(0, Math.floor(box.scrollTop / rowHeight) - 4),
      j = Math.min(i + Math.max(36, Math.ceil(box.clientHeight / rowHeight) + 10), data.length);
    let gap = h => `<tr><td colspan="10" style="height:${h*rowHeight}px;padding:0;border:0"></td></tr>`;
    $('tbody').innerHTML = data.length ? gap(i) + data.slice(i, j).map((r, k) =>
      `<tr tabindex="0" data-id="${r.c}"><td>${i+k+1}</td><td>${pinButton(r.c)}${jump(r.c)}${avatar(r.c,r.name)}${esc(r.name)} <small> · ${kind(r.cat)}</small></td>${[r.s,r.i,r.n,100*r.n/D.total,r.m,r.d].map(x=>'<td>'+fmt(x)+'</td>').join('')}<td>${when(r.last)}</td><td>${change(r.n,r.prev?.[0])}</td></tr>`
      ).join('') + gap(data.length - j) : '<tr><td colspan="10">' + T('Нет результатов', 'No matches') + '</td></tr>'
  };
  box.scrollTop = 0;
  box.onscroll = render;
  render();
  queuePortraits();
}

function parts() {
  let labels = T(['Ночь', 'Утро', 'День', 'Вечер'], ['Night', 'Morning', 'Afternoon', 'Evening']);
  return Object.fromEntries(labels.map((n, i) => [n, D.hours.slice(i * 6, i * 6 + 6).reduce((a, b) => a + b, 0)]))
}

function activity() {
  let days = dateList(D.lo, D.hi),
    counts = [0, 0],
    sum = [0, 0];
  days.forEach(k => {
    let i = +[0, 6].includes(new Date(k + 'T12:00:00').getDay());
    counts[i]++;
    sum[i] += (D.daily[k]?.[0] || 0) + (D.daily[k]?.[1] || 0)
  });
  let months = [...new Set(days.map(d => d.slice(0, 7)))];
  return grid(metric(T('В день', 'Daily average'), fmt(D.total / D.days), 'activity') + metric(T('Серия дней', 'Day streak'), D
      .streak, 'flame') + [T('В среднем за будний день', 'Average per weekday'), T('В среднем за выходной',
      'Average per weekend day')].map((n, i) => metric(n, counts[i] ? fmt(sum[i] / counts[i]) : '—', 'calendar-days')).join(
      ''), 'metrics') +
    grid(heat() + hours() + panel(T('Дни недели', 'Weekdays'), chart(week(), [D.week], [total()], true)) + panel(T(
      'Время суток', 'Time of day'), Object.entries(parts()).map(([k, n], i) => line(k + ' · ' + i * 6 + '–' + (i + 1) * 6,
      fmt(n))).join('')) + panel(T('Рекорды', 'Records'), records()) + panel(T('Месяцы', 'Months'), chart(months, [months.map(
      k => D.months[k] || 0)], [total()], true), 'full'))
}

function media() {
  const size = k => sum(k) || sum('known') === D.total ? fmt(sum(k) / 1048576) + T(' МиБ', ' MiB') : '—';
  const v = Object.entries(D.types),
    sum = k => v.reduce((n, [_, t]) => n + t[k], 0);
  return grid(metric(sent(), fmt(D.sent), 'send') + metric(inc(), fmt(D.total - D.sent), 'inbox') + ['voice', 'round'].map(k =>
        metric(kind(k) + ' · ' + T('мин', 'min'), D.types[k]?.timed ? fmt(D.types[k].ms / 60000) : '—', 'clock-3')).join(''),
      'metrics') +
    grid(daily() + types(), 'split') + grid(panel(T('Размер файлов', 'File size'), line(sent(), size('bs')) + line(inc(), size(
      'bi')) + line(T('С известным размером', 'With size'), sum('known') + ' / ' + D.total) + line(T('С длительностью',
      'With duration'), sum('timed'))) + panel(T('Исходящие / входящие', 'Sent / received'), v.map(([k, t]) => line(kind(k),
      fmt(t.s) + ' / ' + fmt(t.i))).join('')) + table())
}

function findings() {
  let types = Object.fromEntries(Object.entries(D.types).map(([k, v]) => [k, v.n])),
    media = {
      ...types
    };
  delete media.text;
  delete media.other;
  let out = Object.fromEntries(Object.entries(D.daily).map(([d, v]) => [d, v[0]]));
  return [[T('Самый активный личный чат', 'Most active private chat'), people().length ? reportName(people()[0]) : null], [T(
      'Самый активный чат', 'Top chat'), reportName(D.rows[0])], [T('Самый активный месяц', 'Busiest month'), monthName(peak(D
      .months))], [T('Активный день', 'Peak day'), dateStr(peak(sums()))], [T('Время суток', 'Time of day'), peak(parts())], [
      T('Частый формат', 'Top format'), kind(peak(types))], [T('Рекорд за сутки', 'Daily record'), fmt(Math.max(...Object
      .values(sums())))], [T('Серия дней', 'Day streak'), D.streak], [T('День недели', 'Day of week'), week()[peak(D.week)]],
    [T('Пиковый час', 'Peak hour'), peak(D.hours) + ':00'], [T('Личные диалоги', 'Private share'), fmt(D.personal * 100 / D
      .total) + '%'], [T('Отправлено за сутки · рекорд', 'Daily sent record'), fmt(out[peak(out)])], [T('Частое медиа',
      'Top media'), Object.keys(media).length ? kind(peak(media)) : null], [sent() + ' / ' + inc(), fmt(D.sent) + ' / ' + fmt(
      D.total - D.sent)], [T('Изменение за период', 'Period change'), D.prev ? change(D.total, D.prev.total) : null]].filter(
    v => v[1] != null)
}

function wrapped() {
  if (cardMode === 'friend' || cardMode === 'pass') {
    newCard();
    return
  }
  const range = cardMode === 'period';
  let list = [[range ? T('Итоги за период', 'Your Telegram activity') : T('Итоги года', 'Your year on Telegram'), range ?
    dateStr(D.lo) + ' — ' + dateStr(D.hi) : String(year)], [T('Всего сообщений', 'Total messages'), fmt(D.total)]];
  if (people().length) list.push([T('Самый активный личный чат', 'Most active private chat'), reportName(people()[0])], [T(
    'Топ-5', 'Top 5'), people().slice(0, 5).map((r, i) => (i + 1) + '. ' + reportName(r) + '  ·  ' + fmt(r.n))]);
  list.push(...findings().filter(([k]) => k !== T('Самый активный личный чат', 'Most active private chat')).slice(0, 7));
  if (!range && D.yearBefore) list.push([T('Изменение за год', 'Year-over-year change'), change(D.total, D.yearBefore)]);
  reportLabels = list.map(x => x[0]);
  slide = (slide + list.length) % list.length;
  let ctx = $('canvas').getContext('2d'),
    [name, value] = list[slide];
  ctx.fillStyle = '#191919';
  ctx.fillRect(0, 0, 1000, 970);

  function write(s, x, y, size, color = '#f2f2f2') {
    drawText(ctx, s, x, y, size, 860, color, size > 90 ? 3 : 1)
  }
  write('Gram Analytics   /   Wrapped ' + (range ? '' : year), 65, 90, 29);
  write(name, 65, 245, 46, '#aaa');
  if (Array.isArray(value)) value.forEach((v, i) => write(v, 65, 340 + i * 62, 38));
  else write(value, 65, 475, 96);
  const span=Math.round((Date.parse(D.hi)-Date.parse(D.lo))/86400000)+1;
  const keys=range&&span>0&&span<=31?
    Array.from({length:span},(_,i)=>{
      const d=new Date(Date.parse(D.lo)+86400000*i).toISOString().slice(0,10);
      return (D.daily[d]||[]).reduce((a,b)=>a+b,0)
    }):
    range?monthsInRange().map(k=>D.months[k]||0):Array.from({length:12},(_,i)=>D.months[year+'-'+String(i+1).padStart(2,'0')]||0);
  const maximum=Math.max(1,...keys), step=875/Math.max(1,keys.length);
  keys.forEach((n,i)=>{
    ctx.fillStyle=n===maximum?(palette[skin.color]||palette.mono)[0]:'#505055';
    const width=Math.max(1,Math.min(48,step*.76));
    ctx.fillRect(65+i*step+(step-width)/2,847,width,-Math.max(3,155*n/maximum));
  });
  write((slide + 1) + ' / ' + list.length, 65, 920, 26, '#aaa');
  write(T('По данным клиента', 'Recorded activity'), 575, 920, 24, '#aaa')
}
const check = (group, v, n, on) =>
  `<label><input type="checkbox" data-group="${group}" value="${esc(v)}" ${on?'checked':''}>${['pick','exclude'].includes(group)?avatar(v,n.split(' · ')[0]):''}${esc(n)}</label>`;

function settings() {
  let legacy = R.legacy.length ? panel('Activity Stats · ' + T('Отдельный архив', 'Separate archive'), '<div class="choice">' +
    R.legacy.map(([d, s, i, o, p]) => line(d + ' · #' + s, '↓ ' + i + '   ↑ ' + o + '   ' + T('Попытки ', 'Attempts ') + p))
    .join('') + '</div>', 'full') : '';
  return '<div class="settingsSearch"><input type="search" id="preferences" placeholder="' + T('Поиск по настройкам',
      'Search settings') + '"><small role="status" id="matches"></small></div>' +
    '<div id="prefsLayout" class="prefsLayout"><div role="navigation" id="prefsMenu" aria-label="'+title(8)+'"></div><div id="prefsBody">'+btn('prefsBack', T('К разделам','Back to categories'))+grid(appearance() + panel('Gram Analytics ' + releaseVersion, (privacy ? '' : btn('setup', T('Мастер настройки',
        'Setup wizard'))) + btn('releaseOpen', T('Что нового', 'What’s new'))) +
      panel(T('Навигация', 'Navigation'), btn('sideEdit', T('Порядок и избранное', 'Order and favorites'), 'settings-2') + btn(
        'compact', T('Свернуть или развернуть', 'Toggle sidebar'), 'panels-top-left')) +
      panel(T('Импорт и синхронизация', 'Import and sync'), line(T('Сбор', 'Collection'), modeLabel(R.collectionMode.mode)) +
        btn('import', T('Импорт истории', 'Import history'), 'upload') + btn('setup', T('Режим и скорость', 'Mode and speed'))
        ) + storagePanel() + panel(T('Локальный словарь', 'Local vocabulary'), btn('lexicon', R.lexicon.enabled ? T(
        'Отключить и удалить', 'Disable and erase') : T('Подробнее и включить', 'Learn more and enable'))) + panel(indexTitle(),
        btn('modelEdit', T('Настроить экспериментальную модель', 'Configure experimental model'))) + panel(T('Язык и хранение',
          'Language and retention'),
        `<div class="stack"><div class="row"><select id="lang">${opt('ru','Русский',cfg.lang)+opt('en','English',cfg.lang)}</select></div>
 ${check('pause','1',T('Приостановить сбор','Pause collection'),cfg.pause)}
 <label>${T('Хранить','Retention')}<select id="days">${[0,30,90,180,365,730].map(n=>opt(n,n?n+T(' дней',' days'):T('Бессрочно','Forever'),cfg.days)).join('')}</select></label>
 <small>${T('Эти настройки действуют только для выбранного аккаунта. При сокращении срока хранения плагин удалит более старые записи.','These settings apply to this account. A shorter retention period deletes older records.')}</small></div>`
        ) +
      panel(T('Управление данными', 'Data management'),
        `<div class="stack"><div class="actions">${btn('import',T('Импорт','Import'),'upload')+btn('legacy','Activity Stats')+btn('backup',T('Архив .gram','Export .gram'))+btn('restore',T('Объединить из .gram','Merge .gram'))}</div><div class="actions">${btn('clear',T('Очистить период','Clear period'))}</div><p class="muted">${T('Проверьте аккаунт и даты перед импортом или удалением. Архив .gram содержит имена и статистику всех аккаунтов.','Check the account and dates before importing or deleting data. A .gram archive contains names and statistics for every account.')}</p></div>`
        ) +
      panel(T('Исключения аккаунта', 'Account exclusions'), check('collectHidden', '1', T(
          'Учитывать исключённые чаты и типы сообщений при сборе, но скрывать их в отчётах',
          'Store excluded chats and message types but omit them from reports'), cfg.collectHidden) +
        `<div class="row">${['bot','channel','group','saved'].map(k=>check('hide',k,kind(k),cfg.hide.includes(k))).join('')}</div><hr style="border:0;border-top:1px solid var(--line)"><div class="row">${'text voice round photo video audio document gif sticker other'.split(' ').map(k=>check('skip',k,kind(k),cfg.skip.includes(k))).join('')}</div>`
        ) +
      panel(T('Исключить чаты', 'Exclude chats'), '<div class="choice">' + R.chats.map(([id, cat, n]) => check('exclude', id, (
        n || id) + ' · ' + kind(cat), cfg.exclude.includes(id))).join('') + '</div>') + legacy) + btn('save', T(
      'Сохранить настройки', 'Save settings'), 'check', 'primary')+'</div></div>'
}
let syncState = null,
  openMonitor = false;
const importing = s => s && ['dialogs', 'history'].includes(s.stage);

function speedPicker(mode) {
  const modes = [['auto', T('Адаптивный · 0,5–3 с', 'Adaptive · 0.5–3 s')], ['eco', T('Экономный · 1,5 с', 'Economy · 1.5 s')],
    ['normal', T('Стандартный · 1 с', 'Standard · 1 s')], ['fast', T('Быстрый · 0,7 с', 'Fast · 0.7 s')]];
  for (let n = 1; n <= 10; n++) modes.push(['custom-' + n, T('Свой интервал · ', 'Custom delay · ') + n + T(' с', ' s')]);
  return `<label class="between">${T('Скорость импорта','Import speed')}<select id="speedMode">${modes.map(([v,n])=>opt(v,n,mode)).join('')}</select></label>`
}

function importStage(s) {
  if (s.paused) return T('На паузе', 'Paused');
  return {
    dialogs: T('Поиск диалогов', 'Finding chats'),
    history: T('Проверяем сообщения', 'Scanning messages'),
    finished: s.failed || s.partial ? T('Импорт завершён с пропусками', 'Import finished with gaps') : T('Импорт завершён',
      'Import complete'),
    stopped: T('Импорт остановлен', 'Import stopped'),
    error: T('Прервано', 'Interrupted')
  } [s.stage]
}

function duration(n) {
  if (!n) return '—';
  return (n >= 3600 ? Math.floor(n / 3600) + T(' ч ', ' h ') : '') + (n >= 60 ? Math.floor(n % 3600 / 60) + T(' мин', ' min') :
    Math.ceil(n) + T(' сек', ' s'))
}

function waitText(s) {
  return s.wait ? (s.limited ? 'FLOOD_WAIT' : s.retrying ? T('Повтор запроса', 'Retry') : T('Ожидание', 'Waiting')) + ' · ' +
    duration(s.wait) : s.elapsed ? T('Ждём ответ ', 'Waiting ') + duration(s.elapsed) : ''
}

function meter(s) {
  const pc = s.percent;
  const summary = pc == null ? T('Нет оценки', 'No estimate') : fmt(pc) + '%';
  return `<div class="between"><b>${T('Прогресс за этот запуск','Progress this run')}</b><b id="scanPercent">${summary}</b></div>${pc==null?'':'<div class="importTrack"><div style="width:'+pc+'%"></div></div>'}<div class="between" style="margin:8px 0"><small>${T('Завершено чатов','Chats completed')}</small><b>${fmt(s.complete)} / ${fmt(s.total)}</b></div>`

}
let syncFrame = 0;

function statusBar() {
  const bar = $('#sync'),
    s = syncState;
  if (!bar) return;
  if (privacy || !s || s.a !== a) {
    bar.hidden = true;
    return
  }
  for (const el of all('[data-act=full],[data-act=photos]')) el.disabled = !!importing(s);
  bar.hidden = false;
  const detail = [T('Проверено ', 'Scanned ') + fmt(s.scanned), T('Добавлено ', 'Added ') + fmt(s.added), waitText(s) || fmt(s
    .rate) + T(' сообщ./с', ' msg/s'), (s.reason || s.lastError) ? errorText(s.reason || s.lastError) : null].filter(Boolean);
  bar.innerHTML =
    `<div class="grow"><div class="between"><b>${importStage(s)}</b><small>${fmt(s.complete)} / ${fmt(s.total)} ${pluralChat(s.total)}</small></div><p class="muted">${esc(detail.join(' · '))}</p></div>` +
    btn('syncInfo', T('Подробнее', 'Details')) + (importing(s) ? btn('pauseSync', s.paused ? T('Продолжить', 'Resume') : T(
      'Пауза', 'Pause')) : btn('hideSync', '', 'x', '', T('Скрыть', 'Dismiss')));
  if ($('dialog').open && $('#syncMetrics')) paintSync()
}

function paintSync() {
  const s = syncState,
    busy = importing(s),
    details = [];
  const metric = (label, val) => `<div><small>${esc(label)}</small><b>${esc(val)}</b></div>`;
  if (s.failed) details.push(T('Чатов с ошибками · ', 'Chats with errors · ') + fmt(s.failed));
  if (s.partial) details.push(T('Список может быть неполным', 'Dialog list may be incomplete'));
  if (s.reason || s.lastError) details.push(errorText(s.reason || s.lastError));
  if (s.retries) details.push(T('Повторов · ', 'Retries · ') + s.retries);
  const estimate = n => n == null ? '—' : fmt(n);
  if (s.pending) details.push(T('В обработке · ', 'Processing · ') + fmt(s.pending));
  $('#syncMetrics').innerHTML =
    `<div class="between"><b>${importStage(s)}</b><small>${T('Аккаунт ','Account ')+esc(s.a)}</small></div>${meter(s)}<div class="syncTiles">` +
    metric(T('В базе до запуска', 'Stored before import'), estimate(s.saved)) + metric(T('Добавлено за этот запуск',
      'Added this run'), '+' + fmt(s.added)) +
    metric(T('Проверено за запуск', 'Scanned this run'), fmt(s.scanned)) + metric(T('Проверено за последний час',
      'Checked in the past hour'), fmt(s.hour)) +
    metric(T('Скорость за 3 минуты', 'Rate over 3 minutes'), fmt(s.rate) + T(' сообщ./с', ' msg/s')) + metric(T(
      'Осталось примерно', 'Estimated time left'), s.eta ? '≈ ' + duration(s.eta) : busy ? T('Недостаточно данных',
      'Not enough data') : '—') +
    metric(T('Пропущено за запуск', 'Skipped this run'), fmt(s.skipped ?? 0)) + metric(T('Осталось проверить ≈',
      'Left to scan ≈'), estimate(s.remaining)) +
    metric(T('Всего к проверке ≈', 'Run total ≈'), estimate(s.estimate)) + metric(T('Размер базы', 'Database size'), fmt(s.mb) +
      T(' МиБ', ' MiB')) +
    '</div><p class="muted">' + esc([waitText(s) || T('Интервал ', 'Interval ') + fmt(s.interval) + T(' с', ' s'), ...details]
      .join(' · ')) + '</p>';
  const list = $('#countList');
  if (list) list.hidden = !s.counts?.length;
  if (list && s.counts?.length && list.snapshot !== s.counts) {
    list.snapshot = s.counts;
    list.hidden = false;
    list.querySelector('div').innerHTML = s.counts.map(([n, v]) => line(n, '≈ ' + fmt(v))).join('')
  }
  $('#speedMode').disabled = !busy;
  $('#syncActions').innerHTML = (busy ? btn('pauseSync', s.paused ? T('Продолжить', 'Resume') : T('Пауза', 'Pause')) + btn(
    'stopSync', T('Остановить', 'Stop')) : '') + btn('close', busy ? T('Свернуть', 'Minimize') : T('Закрыть', 'Close'), '',
    'primary')
}

function syncInfo() {
  modal(T('Импорт истории', 'History import'), '<div id="syncMetrics"></div><details hidden id="countList"><summary>' + T(
      'Оценка по чатам за этот запуск', 'Run estimates by chat') +
    '</summary><div style="max-height:160px;overflow:auto"></div></details>' + speedPicker(syncState.mode) +
    '<div class="actions" id="syncActions"></div>');
  paintSync()
}

function render() {
  shell();
  statusBar();
  let name = c ? (D.rows[0]?.name || (privacy ? '—' : c)) : page === 7 ? ({
    annual: 'Telegram Wrapped',
    period: 'Telegram Wrapped',
    friend: 'Friendship Wrapped',
    pass: 'Telegram Passport'
  })[cardMode] : title(page);
  let tools = c ? btn('back', T('Назад', 'Back'), 'arrow-left') + pinButton(c) + btn('open', T('Перейти к чату', 'Open chat'),
    'arrow-up-right') : page === 8 ? '' : btn('import', T('Импорт', 'Import'), 'upload');
  if (!c && page === 0 && D.total) tools = btn('editBoard', '', 'settings-2', '', T('Настроить обзор', 'Edit dashboard')) +
    tools;
  let html =
    `<div class="between title"><div class="grow"><h1 class="ellipsis">${c?avatar(c,name):""}${esc(name)}</h1><p class="muted">${period==="all"&&D.total?(!c&&!effectiveScope()?T("Период сводки · ","Summary period · "):T("С первого доступного сообщения · ","From first available message · ")):""}${dateStr(D.lo)} — ${dateStr(D.hi)} · ${T('Сводка на ','Snapshot at ')}${new Date(R.stamp).toLocaleTimeString(T('ru-RU','en-GB'))}${effectiveScope()?' · '+kind(effectiveScope()):''}${qualityLabel()}</p></div> <div class="actions">${tools}</div></div>`;
  html += revealStatisticsEgg();
  let optional = '';
  if (!privacy && !c && page===15 && !importing(syncState)) optional += '<div class="row photoTools">' + btn(
      'photos', T('Обновить аватарки', 'Refresh avatars'), 'refresh-cw') + '<small>' + T(
      'Фото из Telegram хранятся в памяти до закрытия плагина', 'Photos from Telegram stay in memory while the plugin runs') +
    '</small></div>';
  if (!privacy && !c && page === 0 && (D.total || R.hasCursor) && R.inbox?.seenVersion !== releaseVersion)
    html += panel(T('Что нового · ', 'What’s new · ') + releaseVersion, releaseContent() + btn('releaseSeen', T('Понятно',
      'Got it')));
  if (!privacy && page === 0 && !c && !R.welcome && !D.total && !R.hasCursor) html += welcomePanel();
  if (!privacy && page === 0 && !c && !['dialogs', 'history'].includes(syncState?.stage)) optional +=
    '<article class="between" style="margin-bottom:14px"><div class="grow"><b>' + T('Сбор · ', 'Collection · ') + modeLabel(R
      .collectionMode.mode) + '</b><p class="muted">' + (R.collectionMode.depth === 'new' ? T('Только новые сообщения',
      'New messages only') : R.collectionMode.depth === 'range' ? esc(R.collectionMode.lo + ' — ' + R.collectionMode.hi) : T(
      'Вся доступная история', 'All available history')) + '</p></div>' + btn(R.collectionMode.depth === 'new' ? 'setup' :
      'full', R.collectionMode.depth === 'new' ? T('Настроить', 'Configure') : (R.hasCursor ? T('Продолжить импорт',
        'Resume import') : T('Загрузить историю', 'Load history')), 'database') + '</article>';
  if (!c && [0, 2, 3].includes(page)) html += favorites();
  if (page === 7 && !c) html += reportMenu();
  if (page === 14 && !c) html += rewindControls() + memories();
  if (page === 3 && !c && !privacy) html += categoryPanel();
  if (page === 8) html += privacy ? panel(title(8), T('Отключите приватность для изменения данных.',
    'Turn off privacy mode to manage data.')) : settings();
  else if (page === 21 && !c && D.total) html += museumPage();
  else if (page === 19 && !c) html += comparePage();
  else if (page === 20 && !c) html += pulsePage();
  else if (page === 16 && !c) html += calendarPage();
  else if (page === 17 && !c) html += goalsPage();
  else if (page === 15 && !c) html += healthPage();
  else if (page===7 && !c && R.reportShell) html+=reportIntro();
  else if (!D.total) html +=
    `<article class="empty">${icons.database}<h3>${T('За выбранный период нет сообщений','No messages in this period')}</h3><p class="muted">${T('Выберите другой период или импортируйте историю. Часть сообщений может быть недоступна.','Try a different date range or import your history. Some messages may be unavailable.')}</p>${btn('import',T('Импорт истории','Import history'),'upload','primary')}</article>`;
  else if (c) html += detail() + communicationFacts() + communicationForecast() + responsePanel(social()[c]) + (social()[c] ? scorePanel() : '');
  else if (page === 18) html += communicationFacts() + dnaPage();
  else html += [overview, messages, table, table, activity, media, factsPage, showcase, settings, relationships, timeline, race, galaxy, recordsPage, overview][page]
    ();
  if (!c && !D.total && [10,13,21].includes(page)) html += milestonesPanel();
  if ((page === 1 || page === 5 || c) && D.total) html += durationPanel();
  if (R.lexicon.enabled && !privacy) html += emojiSeries(R.lexicon.emoji);
  if (R.details && !privacy) {
    if (c && D.rows[0]?.cat !== 'saved') html += '<div class="actions">' + btn('metadataAsk', R.metaResume ? T(
        'Продолжить дозагрузку', 'Resume metadata fetch') : T('Дозагрузить метаданные', 'Fetch missing details'), 'download') +
      '</div>';
    html += metadataPanels(R.details)
  }
  if ((page === 1 || c) && R.lexicon.enabled) html += panel(T('Словарь · выборка', 'Vocabulary · sample') + ' ' + fmt(R.lexicon
    .samples), R.lexicon.tokens.map(([w, n]) => line(w, fmt(n))).join('') || emptyList());
  $('section').innerHTML = html + optional;
  enhancePage();
  if(page===8 && !privacy) mountPreferences();
  if ($('.table')) rows();
  if ($('canvas')) wrapped();
  if ($('#bars')) paintRace();
  if ($('#orbit')) paintOrbit();
  queuePortraits()
}

function dateDialog() {
  modal(T('Период', 'Date range'),
    `<div class="row"><input id="lo" type="date" min="2013-01-01" max="${ago(0)}" value="${from||ago(29)}"><input id="hi" type="date" max="${ago(0)}" value="${until||ago(0)}"></div>`,
    btn('apply', T('Применить', 'Apply'), 'check', 'primary'))
}
const selected = g => all('input[data-group="' + g + '"]:checked').map(i => i.value);

function choose() {
  modal(T('Выберите чаты', 'Select chats'),
    `<p class="muted">${a} · ${dates().lo?dateStr(dates().lo):'2013'} — ${dateStr(dates().hi)}</p><input id="search" placeholder="${T('Поиск','Search')}"><div class="choice">${choices.map(([code,cat,n])=>check('pick',code,(n||code)+' · '+kind(cat),false)).join('')}</div>`,
    btn('all', T('Выбрать показанные чаты', 'Select visible chats')) + btn('start', T('Импортировать', 'Import'), 'upload',
      'primary'))
}

function run(action) {
  if (action.startsWith('prefs') && preferencesAction(action)) return;
  if (!R && !/^nav\d+$|^refresh$/.test(action)) return;
  if (action==='stopCheck') {
    msg('stopView',{seq});
    pendingView=0;
    loadingKey='';
    load();
    return
  }
  if (pendingView && !/^(nav\d+|card-[a-z]+|stopReport|generateReport|refresh|privacy|cancel|close|dates|apply|stopSync|pauseSync)$/.test(action)) return;
  if (action === 'compact' && R) {
    if ($('#navFind').value) {
      $('#navFind').value = '';
      navVersion = '';
      paintNav()
    }
    skin.compact = !skin.compact;
    applySkin(skin);
    msg('style', {
      quiet: true,
      style: {
        color: 'mono',
        size: 'normal',
        ...skin
      }
    });
    return
  }
  if (action === 'setupChats') {
    msg('dialogs', {
      wizard: true
    });
    return
  }
  if (action === 'setup') {
    if (importing(syncState)) notify(errorText('busy'));
    else setupDialog();
    return
  }
  if (action === 'basic') {
    if (pendingView) return;
    views.clear();
    R.basic = !R.basic;
    if (R.basic) clearTrail();
    msg('basic', {
      basic: R.basic
    });
    if (R.basic && !basicPages.includes(page)) {
      page = 0;
      reset();
      load()
    } else {
      shell();
      trailReady()
    }
    return
  }
  if (action === 'releaseOpen') {
    modal('Gram Analytics ' + releaseVersion, releaseContent(), btn('close', T('Закрыть', 'Close')));
    return
  }
  if (action === 'releaseSeen') {
    msg('inbox', {
      action: 'releaseSeen'
    });
    return
  }
  if (action.startsWith('forgetYes') || action.startsWith('recoverDb') || ['yes-reset', 'yes-clear', 'yes-restore',
      'yes-settings'].includes(action)) clearTrail();
  if (action === 'trailBack' || action === 'trailNext') {
    trailGo(action === 'trailBack');
    return
  }
  if (museumAction(action) || groupAction(action)) return;
  if (action === 'forget') {
    const code = $('#forgetScope').value;
    if (!code) return;
    const account = code === 'account';
    const name = account ? T('Весь аккаунт ', 'Entire account ') + a : $('#forgetScope').selectedOptions[0].textContent;
    modal(T('Удалить локальную статистику?', 'Delete local statistics?'), '<b>' + esc(name) + '</b><p>' + T(
      'Плагин удалит записи, связанные заметки и позиции импорта. Сообщения в Telegram и резервные копии останутся. Новые сообщения могут снова попасть в статистику.',
      'This removes local records, linked notes and import checkpoints. Telegram messages and backups stay intact. New messages may appear in future reports.'
      ) + '</p>', btn('forgetYes' + code, T('Удалить', 'Delete')));
    return
  }
  if (action.startsWith('forgetYes') && !privacy) {
    let code = action.slice(9);
    $('dialog').close();
    wait(false);
    msg('forget', {
      confirm: true,
      account: code === 'account',
      code: code === 'account' ? '' : code
    });
    return
  }
  if (action === 'lexicon') {
    modal(T('Локальный словарь', 'Local vocabulary'), R.lexicon.enabled ? T(
      'Удалить счётчики слов и эмодзи этого аккаунта? Отдельные резервные копии останутся.',
      'Erase word and emoji counts for this account? Separate backups will remain.') : T(
      'Плагин считает слова и эмодзи из заданного списка в новых записях. Счётчики хранятся по чатам, дням и типам сообщений. Тексты и ссылки не сохраняются. Счётчики входят в незашифрованные копии SQLite.',
      'Only new records count. The plugin tallies words and emoji from a fixed list by chat, day and message type. It discards text and links. Unencrypted SQLite backups include the counts.'
      ), btn('lexConfirm', T('Подтвердить', 'Confirm')));
    return
  }
  if (action === 'lexConfirm') {
    $('dialog').close();
    msg('lexicon', {
      enable: !R.lexicon.enabled,
      confirm: true
    });
    return
  }
  if (action === 'compareApply') {
    const dates = ['comp1', 'comp2', 'comp3', 'comp4'].map(id => $('#' + id).value);
    if (dates.some(d => !d || d < '2013-01-01' || d > ago(0)) || dates[0] > dates[1] || dates[2] > dates[3]) {
      notify(T('Проверьте даты', 'Check dates'));
      return
    }
    compareRange = dates.slice(0, 2);
    [from, until] = dates.slice(2);
    period = 'custom';
    load();
    return
  }
  if (action === 'privacy') {
    views.clear();
    positions.clear();
    privacy = !privacy;
    currentGroup = '';
    groupSelection.clear();
    reset();
    selectedPeers = [];
    friend = '';
    photos.clear();
    availablePhotos.clear();
    photoOwner = null;
    previewToken++;
    $('#toast').hidden = true;
    $('dialog').close();
    $('dialog').innerHTML = '';
    $('section').innerHTML = '';
    $('#sync').hidden = true;
    document.documentElement.toggleAttribute('data-private', privacy);
    load();
    return
  }
  if (privacy && ['photos', 'import', 'open', 'full', 'backup', 'archive', 'restore', 'makeSnapshot', 'syncInfo', 'schedule',
      'addnotes', 'addgoals', 'healthExport'].includes(action)) return;
  if (factAction(action) || metadataAction(action) || builderAction(action) || sidebarAction(action) || dashboardAction(action) || dnaAction(
    action) || calendarAction(action) || studioAction(action) || styleAction(action) || newActions(action)) return;
  if (action === 'yearAgo') {
    rewindYear();
    return
  }
  if (action === 'todayRewind') {
    pastDay = ago(0);
    load();
    return
  }
  if (action.startsWith('nav')) {
    if ($('#navFind').value) {
      $('#navFind').value = '';
      navVersion = '';
    }
    const destination = Number(action.slice(3));
    page = destination===2 ? 3 : destination;
    reset();
    if (destination===2) filter='person';
    load(false,false,destination===2);
    return
  }
  if (action === 'close' && $('#syncMetrics')) {
    $('dialog').close();
    return
  }
  if (action === 'close' || action === 'cancel') {
    if ($('#progress')) msg('cancel');
    $('dialog').close();
    return
  }
  if (action === 'prev' || action === 'next') {
    slide += action === 'next' ? 1 : -1;
    wrapped();
    return
  }
  if (action === 'all') {
    all('[data-group="pick"]').forEach(el => {
      if (!el.parentNode.hidden) el.checked = true
    });
    return
  }
  if (action === 'start') {
    let codes = selected('pick');
    if (!codes.length) return;
    $('dialog').close();
    wait();
    msg(source, {
      codes
    });
    return
  }
  if (action === 'apply') {
    let l = $('#lo').value,
      h = $('#hi').value;
    if (!l || !h || l > h || l < '2013-01-01' || h > ago(0)) {
      notify(T('Проверьте даты', 'Check dates'));
      return
    }
    from = l;
    until = h;
    period = 'custom';
    $('dialog').close();
    load();
    return
  }
  if (action === 'photos') {
    wait();
    msg('photos');
    return
  }
  if (action === 'syncInfo') {
    syncInfo();
    return
  }
  if (action === 'pauseSync') {
    msg('control', {
      paused: !syncState.paused
    });
    return
  }
  if (action === 'stopSync') {
    msg('cancel');
    return
  }
  if (action === 'hideSync') {
    syncState = null;
    statusBar();
    return
  }
  if (action === 'full') {
    if (R.collectionMode.depth === 'new') {
      setupDialog();
      return
    }
    if (importing(syncState)) {
      if (syncState.a === a) syncInfo();
      return
    }
    modal(T('Импорт Telegram', 'Telegram import'), '<p>' + esc(a) + ' · ' + modeLabel(R.collectionMode.mode) + (R.collectionMode
        .lo ? ' · ' + esc(R.collectionMode.lo) + ' — ' + esc(R.collectionMode.hi) : '') + '</p><p>' + (R.hasCursor ? T(
        'Импорт продолжится с сохранённых позиций. В остальных чатах плагин проверит новые сообщения.',
        'Resume from saved checkpoints and check completed chats for new messages.') : T(
        'Запросить доступную историю у Telegram?', 'Request available history from Telegram?')) + '</p>' + speedPicker(R
      .mode) + '<small>' + T(
        'Если Telegram ограничит частоту запросов, импорт приостановится. Можно свернуть это окно и оставить клиент открытым.',
        'Import pauses when Telegram limits requests. You can minimize this window while the client is running.') + '</small>',
      btn('beginFull', R.hasCursor ? T('Продолжить импорт', 'Resume import') : T('Начать импорт', 'Start import'), 'download',
        'primary'));
    return
  }
  if (action === 'beginFull') {
    const mode = $('#speedMode').value;
    $('dialog').close();
    openMonitor = true;
    msg('full', {
      mode
    });
    return
  }
  if (action === 'dates') {
    dateDialog();
    return
  }
  if (action === 'refresh' || action === 'back') {
    if (action === 'back') {
      c = '';
      slide = 0
    }
    load(action === 'refresh');
    return
  }
  if (action === 'open') {
    openChat(c);
    return
  }
  if (action === 'export') {
    modal(T('Экспорт за период', 'Period export'), (c ? T('Открытый чат', 'Current chat') : groupFilter() ? T(
          'Выбранная категория', 'Selected category') : effectiveScope() ? kind(effectiveScope()) : T('Все чаты',
        'All chats')) + ' · ' + (privacy ? T('Без имён и ID. Точные даты и показатели сохраняются.',
        'Names and IDs removed. Exact dates and counts remain.') : T(
        'В CSV и JSON попадут имена и ID. Чтобы скрыть их, включите режим приватности перед экспортом.',
        'CSV and JSON include names and IDs. Turn on privacy mode before exporting to remove them.')), btn('json', 'JSON') +
      btn('csv', 'CSV'));
    return
  }
  if (action === 'import') {
    if (importing(syncState)) {
      if (syncState.a === a) syncInfo();
      else notify(errorText('busy'));
      return
    }
    if (R.collectionMode.depth === 'new') {
      setupDialog();
      return
    }
    modal(T('Импорт истории', 'Import history'),
      `<p>${T('Для импорта из Telegram откройте нужный аккаунт и подключитесь к сети. Для файла JSON проверьте ID владельца. Выберите чаты из списка. Повторные сообщения не увеличат счётчик.','For Telegram, switch to the account you want to import and connect to the internet. For JSON, check the owner ID. Choose chats from the list. Duplicate messages count once.')}</p><p class="muted">${a} · ${dates().lo?dateStr(dates().lo):'2013'} — ${dateStr(dates().hi)}</p>`,
      btn('full', T('Сбор · ', 'Collection · ') + modeLabel(R.collectionMode.mode), 'database') + btn('archive',
        'Telegram Desktop JSON') + btn('dialogs', 'Telegram'));
    return
  }
  if (action === 'save') {
    let next = {
      collectHidden: !!selected('collectHidden').length,
      theme: $('#theme').value,
      lang: $('#lang').value,
      pause: !!selected('pause').length,
      hide: selected('hide'),
      skip: selected('skip'),
      exclude: [...cfg.exclude.filter(code => !R.chats.some(x => x[0] === code)), ...selected('exclude')],
      days: Number($('#days').value)
    };
    if (next.days && (!cfg.days || next.days < cfg.days)) {
      window.pending = next;
      modal(T('Удалить старые события выбранного аккаунта?', 'Delete older events for this account?'), next.days + T(' дней',
        ' days'), btn('yes-settings', T('Подтвердить', 'Confirm')));
      return
    }
    msg('settings', {
      cfg: next,
      style: {
        color: 'mono',
        size: 'normal',
        ...skin
      }
    });
    return
  }
  if (['clear', 'reset', 'restore'].includes(action)) {
    modal(action === 'reset' ? T('Удалить статистику всех аккаунтов?', 'Delete all accounts’ statistics?') : action ===
      'clear' ? T('Очистить выбранный период?', 'Clear selected period?') : T('Объединить данные всех аккаунтов из копии?',
        'Merge data for all accounts in this backup?'), action === 'clear' ? a + ' · ' + D.lo + ' — ' + D.hi : T(
        'Операция затрагивает все аккаунты.', 'This affects all accounts.'), btn('yes-' + action, T('Подтвердить', 'Confirm'))
      );
    return
  }
  $('dialog').close();
  if (action.startsWith('yes-')) {
    wait(false);
    msg(action.slice(4), {
      confirm: true,
      cfg: window.pending,
      style: {
        color: 'mono',
        size: 'normal',
        ...skin
      }
    });
    return
  }
  if (action === 'png' || action === 'pdf') {
    exportCard(action);
    return
  }
  if (['archive', 'dialogs', 'legacy', 'json', 'csv', 'backup'].includes(action)) {
    wait(action === 'archive' || action === 'backup');
    msg(action, ['csv', 'json'].includes(action) ? {
      c
    } : {})
  }
}
document.addEventListener('click', e => {
  const target = e.target.closest('[data-jump],[data-pin],[data-day]');
  if (target) {
    if (target.dataset.jump) openChat(target.dataset.jump, Number(target.dataset.mid));
    if (target.dataset.pin) msg('pin', {
      c: target.dataset.pin
    });
    if (target.dataset.day) {
      pastDay = target.dataset.day;
      load()
    }
    return
  }
  let item = e.target.closest('[data-act],[data-id],[data-sort]');
  if (!item) return;
  if (item.dataset.act) run(item.dataset.act);
  if (item.dataset.id) {
    c = item.dataset.id;
    load()
  }
  if (item.dataset.sort) {
    let key = item.dataset.sort;
    desc = key === sort ? !desc : true;
    sort = key;
    render();
    if (trail.current) Object.assign(trail.current, {
      sort,
      desc
    })
  }
});
document.addEventListener('change', e => {
  let {
    id,
    value
  } = e.target;
  if (id === 'localGroup') {
    currentGroup = value;
    reset();
    load();
    return
  }
  if (id === 'scope') {
    scope = value;
    reset();
    load();
    return
  }
  if (id === 'maskNames') {
    privateReport = e.target.checked;
    slide = 0;
    render();
    return
  }
  if (id === 'theme') {
    document.documentElement.className = cfg.theme = value;
    applySkin(skin);
    msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin},quiet:true});
    return
  }
  if (id === 'motion') {
    skin.motion = value;
    applySkin(skin);
    msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin},quiet:true});
    return
  }
  if (id === 'density' || e.target.dataset.group==='snow' || id==='snowOpacity') {
    if (id === 'density') skin.size = value;
    else if(id==='snowOpacity') skin.snowOpacity=Number(value);
    else skin.snow = e.target.checked;
    applySkin(skin);
    msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin},quiet:true});
    return
  }
  if (id === 'speedMode') {
    if ($('#syncMetrics')) msg('control', {
      mode: value
    });
    return
  }
  if (id === 'period') {
    if (value === 'custom') {
      e.target.value = period;
      dateDialog();
      return
    }
    period = value
  } else if (id === 'year') {
    year = Number(value);
    slide = 0
  } else if (id === 'account') {
    photos.clear();
    availablePhotos.clear();
    photoOwner = null;
    lastWanted = '';
    previewToken++;
    currentGroup = '';
    groupSelection.clear();
    selectedPeers = [];
    friend = '';
    a = Number(value);
    reset()
  } else if (id === 'sort' || id === 'filter') {
    if (id === 'sort') {
      sort = value;
      desc = true
    } else filter = value;
    render();
    return
  } else return;
  load()
});
document.addEventListener('input', e => {
  if (e.target.id === 'preferences') {
    preferenceSearch(e.target.value);
  }
  if (e.target.id === 'find') {
    find = e.target.value;
    rows()
  }
  if (e.target.id === 'search') all('[data-group="pick"]').forEach(el => el.parentNode.hidden = !el.parentNode.textContent
    .toLowerCase().includes(e.target.value.toLowerCase()))
});
$('dialog').oncancel = () => {
  if ($('#progress')) msg('cancel')
};
document.addEventListener('mousemove', e => {
  let node = e.target.closest('[data-tip]'),
    tip = $('#tip');
  tip.hidden = !node;
  if (node) {
    tip.textContent = node.dataset.tip;
    tip.style.left = Math.min(e.clientX + 13, innerWidth - tip.offsetWidth - 12) + 'px';
    tip.style.top = Math.min(e.clientY + 15, innerHeight - tip.offsetHeight - 10) + 'px'
  }
});

function reply(r) {
  if ('healthCount' in r || r.checkStage) {
    if(r.request!==seq || r.a!==a || page!==15 || !R?.health)return;
    if(r.checkStage){
      const label=document.getElementById('checkPhase');
      if(label)label.textContent=[null,'1/3 · SQLite',T('2/3 · Пересчёт','2/3 · Recount'),T('3/3 · Сверка','3/3 · Totals')][r.checkStage]
    }else{
      R.health.messages=r.healthCount;
      const target=document.querySelector('[data-health-count] .metric');
      if(target)target.textContent=fmt(r.healthCount)
    }
    return
  }
  if (r.seq && (r.seq !== seq || !loadingKey)) return;
  if (r.error && !r.seq && (!R || pendingView && r.error === 'account')) r.seq = seq;
  if (r.seq && r.a && a && r.a !== a) return;
  if (r.seq && r.error) clearTrail();
  if (r.seq) {
    loadingKey = '';
    clearTimeout(pendingTimer);
    clearTimeout(viewTimer);
    pendingView = 0;
    $('section').removeAttribute('aria-busy');
    if (r.unchanged) {
      const hit=views.get(currentKey);
      if(!hit){load(true);return}
      r={...hit.r,seq:r.seq,job:r.job}
    }
    if (r.error) views.delete(currentKey)
  }
  if (r.done || r.pinUpdate || r.sync || r.metadata) {
    views.clear();
    if ((r.done && !r.path) || r.metadata) loadingKey = ''
  }
  if ((r.styled || r.choices) && r.a && r.a !== a) return;
  if ('nativeOpen' in r) {
    if (r.nativeOpen === previewToken) $('dialog').close();
    return
  }
  if ('preview' in r) {
    if (r.preview === previewToken && $('dialog').open) chatPanel(r);
    return
  }
  if (r.styled) {
    if (!R) return;
    R.style={...skin};
    for(const hit of views.values())if(hit.r.a===a){
      hit.r.style={...skin};
      hit.r.cfg={...hit.r.cfg,theme:cfg.theme};
    }
    if (r.quiet) return;
    notify(T('Оформление сохранено', 'Appearance saved'));
    return
  }
  if (r.pinUpdate) {
    if (r.a === a) {
      R.pins = r.pinUpdate;
      const y = $('section').scrollTop,
        ty = $('.table')?.scrollTop;
      render();
      $('section').scrollTop = y;
      if ($('.table')) $('.table').scrollTop = ty || 0
    }
    return
  }
  if (privacy && (r.photos || r.preview || r.choices)) return;
  if (privacy && r.job) delete r.job.counts;
  if (privacy && r.path) r.path = T('Файл сохранён', 'File saved');
  if (r.photos) {
    if (r.photoOwner !== a) return;
    photoOwner=a;
    if (r.first) {
      photos.clear();
      photoOwner = a;
      availablePhotos = new Set(r.available || []);
      lastWanted = ''
    }
    for (const [id, b64] of Object.entries(r.photos))
      if (typeof b64==='string' && b64.length<=87384 && /^[A-Za-z0-9+/]+=*$/.test(b64)) remember(photos,id,b64,96);
    if (r.last) {
      applyPhotos();
      visiblePortraits()
    }
    return
  }
  if (r.photoDone != null) {
    $('dialog').close();
    notify(T('Фото в списке · ', 'Photos listed · ') + fmt(r.photoDone) + (r.partial ? T(' · список неполный',
      ' · incomplete list') : ''));
    return
  }
  if (r.sync) {
    if (privacy) delete r.sync.counts;
    if (!privacy && !r.sync.counts && r.sync.stage === 'history' && syncState?.a === r.sync.a) r.sync.counts = syncState.counts;
    syncState = r.sync;
    if (!syncFrame) syncFrame = requestAnimationFrame(() => {
      syncFrame = 0;
      statusBar()
    });
    if (openMonitor) {
      openMonitor = false;
      syncInfo()
    }
    if (['finished', 'stopped', 'error'].includes(r.sync.stage)) load(true);
    return
  }
  if ('job' in r) syncState = r.job;
  if (r.metaProgress || r.metadata) {
    const [checked, changed, more] = r.metaProgress || r.metadata;
    const label = T('Проверено ', 'Checked ') + fmt(checked) + T(' · Обновлено ', ' · Updated ') + fmt(changed);
    if (r.metaProgress) {
      if ($('#progress')) $('#progress').textContent = label;
      return
    }
    $('dialog').close();
    notify(label + (more ? T(' · Можно продолжить', ' · More available') : ''));
    load();
    return
  }
  if (r.wizard) {
    if (!privacy && r.a === a && $('dialog').open && $('#wKnown')) {
      const ids = $('#include').value.split(/[,;\s]+/);
      $('#wKnown').innerHTML = r.choices.map(([id, cat, n]) => check('wList', id, (n || id) + ' · ' + id, ids.includes(id)))
        .join('');
      $('#wKnown').parentElement.open = true
    }
    return
  }
  if (r.progress) {
    let [n, m, i, j] = r.progress;
    if ($('#progress')) $('#progress').textContent = (i ? i + ' / ' + j + ' · ' : '') + T('Проверено ', 'Scanned ') + fmt(n) +
      T(' · Добавлено ', ' · Added ') + fmt(m);
    return
  }
  if (!r.data && $('dialog').open) $('dialog').close();
  if (r.error) {
    openMonitor = false;
    trailButtons();
    let text = errorText(r.error);
    notify(text);
    if (page===7&&!c){$('section').innerHTML=reportMenu()+'<article role="alert">'+esc(text)+' '+btn('refresh',T('Повторить','Retry'))+' '+btn('stopReport',T('К выбору','Back to options'))+'</article>';return}
    if (!$('section article')) $('section').innerHTML = (page === 14 ? rewindControls() : '') +
      `<div class="empty">${esc(text)}<br>${btn('refresh',T('Повторить','Retry'))}</div>`;
    return
  }
  if (r.choices) {
    choices = r.choices;
    source = r.source;
    if (choices.length) choose();
    else notify(T('Нет доступных чатов', 'No available chats'));
    return
  }
  if (r.done) {
    notify(r.path || (r.cancelled ? T('Остановлено', 'Stopped') : r.added != null ? T('Добавлено ', 'Added ') + fmt(r.added) :
      T('Готово', 'Done')));
    if (!r.path || r.refreshHealth) load(!r.localSave);
    return
  }
  if (photoOwner !== r.a) {
    photos.clear();
    availablePhotos.clear();
    lastWanted = '';
    photoOwner = null
  }
  if (R && (R.a !== r.a || cfg.lang !== r.cfg.lang)) {
    clearTimeout(timer);
    $('#toast').hidden = true;
    $('#toast').textContent = ''
  }
  if (!a && r.a) currentKey = currentKey.replace(/^\[0,/, '[' + r.a + ',');
  if(r.reportShell)reportPeople=r.reportPeople||[];
  R = r;
  D = r.data;
  a = r.a;
  cfg = r.cfg;
  skin = {
    ...r.style
  };
  if (r.basic && !basicPages.includes(page)) {
    page = 0;
    reset();
    load();
    return
  }
  storeView(r);
  render();
  restorePosition();
  trailReady();
  schedulePulse();
  if (a && !privacy && r.firstSetup && !setupSeen.has(a) && !$('dialog').open) {
    setupSeen.add(a);
    setupDialog()
  }
  if (r.warning) notify(errorText(r.warning))
}
$('dialog').addEventListener('close', () => {
  if (!$('dialog').open && $('#chatPane')) {
    $('dialog').innerHTML = '';
    previewToken++
  }
});
exd.onMessage(r => {
  try {
    reply(r)
  } catch (err) {
    notify(T('Ошибка интерфейса', 'Interface error'));
    console.error(err)
  }
});
load();

function errorText(code) {
  const flood = String(code).match(/^FLOOD(?:_PREMIUM)?_WAIT_(\d+)$/);
  if (flood) return T('Telegram ограничил запросы. Повторите через ', 'Telegram rate limit. Retry in ') + duration(Number(flood[
    1]));
  const tips = {
    account: T('Откройте выбранный аккаунт в клиенте и повторите запрос.',
      'Switch to the selected account in the client and try again.'),
    busy: T('Дождитесь окончания импорта или остановите его.', 'Wait for the import to finish or stop it first.'),
    privacy: T('Чтобы продолжить, отключите режим приватности.', 'Turn off privacy mode to continue.'),
    peer: T('Не удалось открыть чат. Проверьте доступ к нему в клиенте.',
      'Chat unavailable. Check that you can open it in the client.'),
    blocked: T('Клиент отклонил запрос. Проверьте разрешения плагина.',
      'The client blocked the request. Check plugin permissions.'),
    request: T('Нет ответа от Telegram. Проверьте подключение и повторите запрос.',
      'Telegram did not respond. Check your connection and retry.'),
    TimeoutError: T('Время ожидания истекло. Повторите запрос. Позиция импорта сохранена.',
      'The request timed out. Retry from the saved checkpoint.'),
    ValueError: T('Проверьте выбранные даты, настройки и формат файла.', 'Check the date range, settings and file format.'),
    OperationalError: T('Не удалось открыть или изменить базу. Проверьте свободное место и доступ к папке плагина.',
      'Database unavailable. Check disk space and access to the plugin folder.'),
    PermissionError: T('Нет доступа к файлу. Проверьте права на папку плагина.',
      'File access denied. Check permissions on the plugin folder.')
  };
  return Object.hasOwn(tips, code) ? tips[code] : T('Операция не выполнена. Код ошибки · ', 'Operation failed. Error code · ') +
    String(code).slice(0, 60)
}
