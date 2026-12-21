'use strict';
let reportRunKey='',reportPeople=[];
function reportKey(){return JSON.stringify([a,privacy,cardMode,dates(),effectiveScope(),groupFilter(),cardMode==='friend'?friend:''])}
function reportPicker(){
  if(cardMode!=='friend')return '';
  if(privacy)return '<p>'+T('Отключите приватный режим для выбора собеседника.','Turn off privacy mode to select a contact.')+'</p>';
  if(!reportPeople.length)return noPeers();
  if(!reportPeople.some(r=>r[0]===friend))friend=reportPeople[0][0];
  return '<label>'+T('Собеседник ','Contact ')+'<select id="friend">'+reportPeople.map(([id,n],i)=>opt(id,privateReport?T('Чат ','Chat ')+(i+1):n,friend)).join('')+'</select></label>';
}
function reportIntro(){
  const picker=reportPicker();
  return '<article>'+picker+'<p>'+T('Выберите тип и период. Данные считаются локально по запросу.','Choose a type and dates. Statistics are calculated locally on demand.')+'</p>'+
    (cardMode!=='friend'||(!privacy&&reportPeople.length)?btn('generateReport',T('Сформировать отчёт','Generate report'),'chart-column','primary'):'')+'</article>'
}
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
  const goals = extra().milestones || [];
  const sentCount=D.sent||0;
  const targets=[1,100,1000,5000,10000,25000,50000,100000,250000,500000,1000000,2000000,5000000,10000000];
  for(let base=10000000;base<=sentCount;base*=10) targets.push(base*2,base*5,base*10);
  const next=targets.find(x=>x>sentCount), percent=sentCount/next*100;
  const label=new Intl.NumberFormat(cfg.lang==='ru'?'ru':'en',{maximumFractionDigits:2}).format(percent)+'%';
  return panel(T('Рубежи исходящих сообщений', 'Sent milestones'), goals.map(([n,d,id,mid,name,t,k]) =>
    `<div class="item goal" data-jump="${id}" data-mid="${mid}"><b>${fmt(n)}</b>${avatar(id,name||id)}<div class="grow ellipsis">${esc(name||id)}<small>${dateStr(d)} · ${kind(k)}</small></div>${jump(id,mid)}</div>`
    ).join('')+`<article class="item goal nextMilestone"><div class="grow"><b>${fmt(sentCount)} / ${fmt(next)}</b><small>${T('Осталось','Remaining')} ${fmt(next-sentCount)} · ${label}</small><progress max="${next}" value="${sentCount}" aria-label="${T('Следующий рубеж','Next milestone')}"></progress></div></article>`)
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
      `<details data-month="${k}"><summary><span>${monthName(k)}</span>${ranks[k]?.length?avatar(ranks[k][0][0],names[ranks[k][0][0]]):''}<span class="grow ellipsis">${esc(names[ranks[k]?.[0]?.[0]]||'—')}</span><small>${fmt(D.months[k])} · ${total()}</small></summary>${line(sent(),fmt(out[k]||0))}${line(inc(),fmt(D.months[k]-(out[k]||0)))}</details>`
      ).join('') + '</div>') + milestonesPanel())
}

// Closed months only need their summary. Keep the complete ranking available
// without creating thousands of invisible nodes or observing their portraits.
document.addEventListener('toggle',event=>{
  const box=event.target;
  if(!box.open||!box.matches?.('.tracklist details[data-month]')||!box.isConnected||box.dataset.filled)return;
  const k=box.dataset.month,ranks=extra().ranks||{};
  const names=Object.fromEntries(people().map(r=>[r.c,r.name]));
  box.insertAdjacentHTML('beforeend',(ranks[k]||[]).map(([id,n],i)=>`<div class="item" data-id="${id}"><small>#${i+1}</small>${avatar(id,names[id])}<span class="grow ellipsis">${esc(names[id])}</span><b>${fmt(n)}</b></div>`).join(''));
  box.dataset.filled='1';
},true);

let frames = [], raceNames = {}, raceUnit='month', raceMetric=1, raceTop=10;
function motionAllowed(){
 return !matchMedia('(prefers-reduced-motion: reduce)').matches && !['none','off'].includes(document.documentElement.dataset.motion)
}
function stopRace() {
  if(raceTimer!==null) cancelAnimationFrame(raceTimer);
  raceTimer=null;
}
function makeRaceFrames(ranks,unit,mode,metric,limit){
  const keys=Object.keys(ranks).sort(), frames=[], acc=new Map;
  if(!keys.length)return frames;
  for(let key=keys[0];key<=keys.at(-1);){
    const rows=(ranks[key]||[]).map(row=>[row[0],row[metric]||0]);
    for(const [id,n] of rows)acc.set(id,(acc.get(id)||0)+n);
    const top=(mode==='sum'?[...acc]:rows).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).slice(0,limit);
    frames.push({key,top});
    if(unit==='year'){key=String(Number(key)+1);continue}
    const d=new Date(key+(unit==='month'?'-01':'')+'T12:00:00Z');
    if(unit==='week')d.setUTCDate(d.getUTCDate()+7);else d.setUTCMonth(d.getUTCMonth()+1);
    key=d.toISOString().slice(0,unit==='week'?10:7);
  }
  return frames;
}
function race(){
  stopRace();
  const ranks=(extra().raceRanks||{})[raceUnit]||{};
  raceNames=Object.fromEntries(people().map(r=>[r.c,r.name]));
  frames=makeRaceFrames(ranks,raceUnit,raceMode,raceMetric,raceTop);
  raceAt=Math.max(0,Math.min(raceAt,frames.length-1));
  const controls=`<label>${T('Шаг','Step')} <select id="raceUnit">${[['week',T('Неделя','Week')],['month',T('Месяц','Month')],['year',T('Год','Year')]].map(([k,n])=>opt(k,n,raceUnit)).join('')}</select></label>
    <label>${T('Метрика','Metric')} <select id="raceMetric">${[T('Все сообщения','All messages'),sent(),inc(),T('Символы','Characters'),T('Голосовые','Voice messages'),T('Медиа','Media')].map((v,i)=>opt(i+1,v,raceMetric)).join('')}</select></label>
    <label>${T('Топ','Top')} <select id="raceTop">${[5,10,15,20].map(v=>opt(v,v,raceTop)).join('')}</select></label>`;
  return '<div class="graphStage">'+panel(T('Рейтинг в динамике','Ranking over time'),'<div class="actions graphOptions">'+controls+graphExpandButton()+'</div>'+tabs(raceMode,[['sum',T('Накопительно','Cumulative')],['month',T('За период','Per interval')]],'mode-')+
  (frames.length?`<div class="between graphOptions"><div id="monthLabel" class="metric"></div>${frames.length>1?`<div class="actions graphOptions">${btn('raceFirst','','skip-back','',T('В начало','First'))}${motionAllowed()?btn('racePlay',T('Старт','Play'),'play','primary'):''}${btn('raceLast','','skip-forward','',T('В конец','Last'))}<label>${T('Скорость','Speed')} <select id="speed">${[2200,1100,550,275,137.5].map(v=>opt(v,1100/v+'×',raceSpeed)).join('')}</select></label></div>`:''}</div><input aria-label="${T('Период','Period')}" id="seek" type="range" min="0" max="${frames.length-1}" value="${raceAt}" ${frames.length<2?'disabled':''}><div id="bars"></div>`:noPeers()))+'</div>'
}
function paintRace(){
 const box=$('#bars'), f=frames[raceAt];
 if(!box||!f)return;
 const {key,top}=f;
 $('#monthLabel').textContent=raceUnit==='month'?monthName(key):raceUnit==='year'?key:dateStr(key);
 $('#seek').value=raceAt;
 box.style.height=Math.max(75,raceTop*43)+'px';
 const current=new Map([...box.querySelectorAll('.racer')].map(el=>[el.dataset.peer,el]));
 const visible=new Set(top.map(x=>x[0]));
 current.forEach((el,id)=>{
   if(visible.has(id)){clearTimeout(el.leave);return}
   if(el.classList.contains('leaving'))return;
   el.classList.add('leaving');el.style.transform='translateY('+43*raceTop+'px)';
   el.leave=setTimeout(()=>el.remove(),motionAllowed()?420:0)
 });
 box.querySelector('.raceEmpty')?.remove();
 if(!top.length){const info=document.createElement('div');info.className='raceEmpty muted';info.textContent=T('Нет данных по этой метрике','No data for this metric');box.append(info)}
 top.forEach(([id,n],i)=>{
   const name=raceNames[id]||id;
   let el=current.get(id);
   if(!el){
    el=document.createElement('div');el.className='racer';el.dataset.peer=id;
    el.innerHTML='<small></small>'+avatar(id,name)+'<span class="ellipsis"></span><div class="track grow"><div></div></div><b></b>';
    el.style.transform='translateY('+43*raceTop+'px)';box.append(el);el.getBoundingClientRect();
   }
   el.classList.remove('leaving');el.classList.toggle('leader',i===0);
   el.style.transform='translateY('+43*i+'px)';
   el.querySelector('small').textContent=i+1;
   el.querySelector('.ellipsis').textContent=name;
   el.querySelector('.ellipsis').title=name;
   el.querySelector('.track div').style.width=n/top[0][1]*100+'%';
   el.querySelector('b').textContent=fmt(n);
 });
 const playing=raceTimer!==null, b=$('[data-act=racePlay]');
 if(b)b.innerHTML=(playing?icons.pause:icons.play)+(playing?T('Пауза','Pause'):T('Старт','Play'));
}
function playRace(){
 if(raceTimer!==null){stopRace();paintRace();return}
 if(frames.length<=1||!motionAllowed())return;
 if(raceAt===frames.length-1)raceAt=0;
 let last=performance.now();
 function step(now){
   if(!$('#bars')||document.hidden){stopRace();return}
   if(now-last>=raceSpeed){raceAt=Math.min(frames.length-1,raceAt+Math.max(1,Math.floor((now-last)/raceSpeed)));last=now;if(raceAt===frames.length-1)stopRace();paintRace()}
   if(raceTimer!==null)raceTimer=requestAnimationFrame(step);
 }
 raceTimer=requestAnimationFrame(step);paintRace();
}
document.addEventListener('visibilitychange',()=>{if(document.hidden){stopRace();paintRace()}});
document.addEventListener('change',e=>{
 const {id,value}=e.target;
 if(!['raceUnit','raceMetric','raceTop'].includes(id))return;
 if(id==='raceUnit'){raceUnit=value;raceAt=0}
 if(id==='raceMetric')raceMetric=+value;
 if(id==='raceTop')raceTop=+value;
 render()
});

let orbitMode='orbital', orbitLimit=120, orbitLabels=true, orbitPeer='', orbitX=0, orbitY=0;
let orbitAccount=null, orbitDrag=null, orbitCache=null, fullscreenStage=null, fullscreenTrigger=null;
const orbitPins=new Map();
function graphExpandButton(){
 return `<button type="button" class="graphExpand" aria-label="${T('Полноэкранный режим','Full screen')}">${icons.maximize||icons['maximize-2']||'⛶'} ${T('Развернуть','Expand')}</button>`;
}
function restoreGraph(){
 if(!fullscreenStage)return;
 const stage=fullscreenStage,trigger=fullscreenTrigger;
 fullscreenStage=fullscreenTrigger=null;
 stage.classList.remove('graphExpanded');
 if(document.fullscreenElement===stage)document.exitFullscreen?.().catch(()=>{});
 if(trigger?.isConnected){
   trigger.innerHTML=(icons.maximize||icons['maximize-2']||'⛶')+' '+T('Развернуть','Expand');
   trigger.setAttribute('aria-label',T('Полноэкранный режим','Full screen'));
   trigger.focus({preventScroll:true});
 }
}
document.addEventListener('fullscreenchange',()=>{if(fullscreenStage&&!document.fullscreenElement&&!fullscreenStage.classList.contains('graphExpanded'))restoreGraph()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&fullscreenStage){e.preventDefault();restoreGraph()}},true);
document.addEventListener('click',async e=>{
 const button=e.target.closest('.graphExpand');
 if(!button)return;
 if(fullscreenStage?.isConnected){restoreGraph();return}
 if(fullscreenStage)restoreGraph();
 const stage=button.closest('.graphStage,.panel');
 if(!stage)return;
 fullscreenStage=stage;fullscreenTrigger=button;
 button.innerHTML=(icons.x||'×')+' '+T('Выйти','Exit full screen');
 button.setAttribute('aria-label',T('Выйти из полноэкранного режима','Exit full screen'));
 try{
   if(!stage.requestFullscreen)throw Error();
   await stage.requestFullscreen();
 }catch(_){if(fullscreenStage===stage&&stage.isConnected)stage.classList.add('graphExpanded')}
},true);
document.addEventListener('click',e=>{
 const node=e.target.closest('#orbit g[data-id]');
 if(!node)return;
 e.stopImmediatePropagation();
 if(orbitDrag?.moved)return;
 orbitPeer=node.dataset.id; paintOrbit()
},true);
function galaxy(){
 if(!people().length)return panel(title(12),noPeers());
 return '<div class="graphStage">'+panel(T('Карта связей','Connection map'),
 `<div class="actions graphOptions"><input id="orbitFind" aria-label="${T('Поиск','Search')}" placeholder="${T('Поиск по контактам','Search contacts')}" value="${esc(orbitFilter)}">
 <label>${T('Расположение','Layout')} <select id="orbitMode">${[['orbital',T('Орбитальный','Orbital')],['radial',T('Радиальный','Radial')],['free',T('Свободный','Free')]].map(([key,label])=>opt(key,label,orbitMode)).join('')}</select></label>
 <label>${T('Контактов','Contacts')} <select id="orbitLimit">${[20,50,120,250].map(v=>opt(v,v,orbitLimit)).join('')}</select></label>
 <label><input type="checkbox" id="orbitLabels" ${orbitLabels?'checked':''}> ${T('Подписи','Labels')}</label>${graphExpandButton()}<button class="orbitCenter">${T('Центр','Center')}</button><button class="orbitReset">${T('Сбросить','Reset')}</button>
 <label>${T('Масштаб','Zoom')} <input type="range" min=".7" max="4" step=".1" value="${orbitScale}" id="orbitZoom"></label></div>
 <p class="muted">${T('Размер точки и толщина линии показывают объём общения; расстояние в радиальном режиме показывает группу интенсивности. Перенос закрепляет узел до сброса.','Node size and line weight indicate message volume. Radius in radial view indicates intensity band. Dragging pins a node until reset.')}</p>
 <div class="orbitLayout"><div id="orbit"></div><div id="orbitFocus" class="muted" role="complementary"></div></div>`)+'</div>'
}
const OC=[450,290], OR=[67,109,151,192,232,269], ORS=[8,24,48,80,120,168,218,270];
function orbitPositions(list,mode){
 const max=list[0]?.n||1,bands=mode==='radial'?[[.34,[]],[.09,[]],[0,[]]]:ORS.map(x=>[x,[]]);
 list.forEach((r,i)=>bands.find(([n])=>mode==='radial'?r.n/max>=n:i<n)[1].push(r));
 const points=[], density=Math.max(.43,Math.min(1,Math.sqrt(60/Math.max(1,list.length))));
 let radialRadius=63;
 const put=(r,angle,ring)=>{
   const pinned=orbitPins.get(r.c), sz=(6+15*Math.sqrt(r.n/max))*density;
   points.push({r,x:pinned?.[0]??(OC[0]+1.45*ring*Math.cos(angle)),y:pinned?.[1]??(OC[1]+ring*Math.sin(angle)),sz,pinned:!!pinned})
 };
 const zones=[];
 bands.forEach(([,rows],b)=>{
   if(mode==='radial'){
    const outerGap=34;
    for(let i=0;i<rows.length;){
      const count=Math.min(rows.length-i,Math.floor(Math.PI*2*radialRadius/(43*density+4)));
      for(let j=0;j<count;j++)put(rows[i+j],2*Math.PI*j/count+(i+b)*.31,radialRadius);
      i+=count; if(i<rows.length)radialRadius+=29;
    }
    zones.push(radialRadius+outerGap/2);
    radialRadius+=outerGap;
   }else{
     const ring=OR[b]||OR.at(-1)+(b-5)*33;
     rows.forEach((r,i)=>put(r,2*Math.PI*i/rows.length+b*.62,ring));
   }
 });
 points.zones=zones;
 if(mode==='free'){
   for(let pass=0;pass<65;pass++){
     let displacement=0;
     for(let i=0;i<points.length;i++)for(let j=i+1;j<points.length;j++){
       let a=points[i],b=points[j], dx=b.x-a.x||.01,dy=b.y-a.y,dist=Math.hypot(dx,dy),gap=a.sz+b.sz+4-dist;
       if(gap<=0||a.pinned&&b.pinned)continue;
       const d=gap*(a.pinned||b.pinned?1:.5); displacement+=d;
       if(!a.pinned){a.x-=dx/dist*d;a.y-=dy/dist*d}
       if(!b.pinned){b.x+=dx/dist*d;b.y+=dy/dist*d}
     }
     if(displacement<.01)break;
   }
 }
 return points;
}
function orbitTransform(){
 const p=$('#orbitScene');
 if(p)p.setAttribute('transform',`translate(${orbitX} ${orbitY}) translate(${OC.join(' ')}) scale(${orbitScale}) translate(${OC.map(n=>-n).join(' ')})`);
}
function paintOrbit(){
 const root=$('#orbit');
 if(!root||orbitDrag?.active)return;
 if(orbitAccount!==R.a){if(orbitAccount!==null){orbitPins.clear();orbitPeer='';orbitX=orbitY=0;orbitScale=1}orbitAccount=R.a}
 const list=people().slice().sort((a,b)=>b.n-a.n||a.c.localeCompare(b.c)).slice(0,orbitLimit);
 const needle=orbitFilter.trim().toLocaleLowerCase();
 const cached=JSON.stringify([orbitMode,list.map(r=>[r.c,r.n]),[...orbitPins]]);
 if(orbitCache?.key!==cached)orbitCache={key:cached,points:orbitPositions(list,orbitMode)};
 const byPeer=new Map(list.map(r=>[r.c,r]));
 const points=orbitCache.points.map(v=>({...v,r:byPeer.get(v.r.c)||v.r}));
 const labels=[], max=list[0]?.n||1;
 const nodes=points.map(({r,x,y,sz,pinned})=>{
   const name=esc(r.name),tip=name+' · '+fmt(r.n),match=!needle||r.name.toLocaleLowerCase().includes(needle);
   const photo=photoURL(r.c);
   if(orbitLabels&&match&&labels.length<18&&(needle||sz>=10)){
     const label=Array.from(r.name).slice(0,15).join(''), w=(label.length*7+12)/orbitScale, h=21/orbitScale, ly=y+sz+h*.75;
     if(!labels.some(l=>Math.abs(l.x-x)<(l.w+w)/2&&Math.abs(l.y-ly)<h))labels.push({x,y:ly,w,label});
   }
   return `<g tabindex="0" role="button" data-id="${r.c}" aria-label="${tip}" data-tip="${tip}" style="opacity:${match?1:.22}"><title>${tip}</title><line x1="450" y1="290" x2="${x}" y2="${y}" stroke="var(--accent)" stroke-width="${.6+3*r.n/max}" opacity=".3"/><circle cx="${x}" cy="${y}" r="${sz}" fill="var(--accent)" stroke="${orbitPeer===r.c||pinned?'var(--fg)':'transparent'}"/>${photo?`<image href="${esc(photo)}" x="${x-sz}" y="${y-sz}" width="${sz*2}" height="${sz*2}" style="clip-path:circle(50%)" preserveAspectRatio="xMidYMid slice"/>`:`<text x="${x}" y="${y+4}" text-anchor="middle" fill="var(--bg)" font-size="11">${esc(Array.from(r.name)[0]||'?')}</text>`}</g>`;
 }).join('');
 const rings=(orbitMode==='radial'?orbitCache.points.zones:orbitMode==='orbital'?OR:[]);
 const zones=[T('Высокая','High'),T('Средняя','Medium'),T('Низкая','Low')];
 const stretch=orbitMode==='radial'?Math.max(0,(rings.at(-1)||0)-265)*1.45:Math.max(0,Math.min(4,Math.ceil((list.length-120)/40)))*55;
 root.innerHTML=`<svg viewBox="${-stretch} ${-stretch} ${900+2*stretch} ${580+2*stretch}" aria-label="${T('Карта связей','Connection map')}"><g id="orbitScene">${rings.map((ry,i)=>`<ellipse cx="450" cy="290" rx="${ry*1.45}" ry="${ry}" stroke="var(--muted)" stroke-opacity=".3" fill="none" stroke-dasharray="3 7"/>${orbitMode==='radial'?`<text x="465" y="${290-ry+15}" fill="var(--muted)" font-size="13">${zones[i]}</text>`:''}`).join('')}${nodes}${labels.map(l=>`<text x="${l.x}" y="${l.y}" text-anchor="middle" fill="var(--fg)" stroke="var(--panel)" stroke-width="4" paint-order="stroke" font-size="${13/orbitScale}">${esc(l.label)}</text>`).join('')}<circle cx="450" cy="290" r="32" fill="var(--card)" stroke="var(--fg)"/><text x="450" y="295" text-anchor="middle" fill="var(--fg)">${T('Вы','You')}</text></g></svg>`;
 orbitTransform();
 const peer=list.find(r=>r.c===orbitPeer);
 $('#orbitFocus').innerHTML=peer?`<div class="item">${avatar(peer.c,peer.name)}<span>${esc(peer.name)}</span></div><p>${fmt(peer.n)} · ${T('сообщений','messages')}</p><button type="button" data-id="${peer.c}">${T('Открыть профиль','Open profile')}</button>`:`<p>${T('Совпадений','Matches')}: ${list.filter(r=>r.name.toLocaleLowerCase().includes(needle)).length} / ${list.length}</p><p>${T('Выберите собеседника на карте.','Select a contact on the map.')}</p>`;
}
function svgPosition(e){
 const svg=$('#orbit svg');
 if(!svg)return null;
 return new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
}
document.addEventListener('wheel',e=>{
 if(!e.target.closest('#orbit svg'))return;
 e.preventDefault(); const p=svgPosition(e), scale=Math.max(.7,Math.min(4,orbitScale*Math.exp(-e.deltaY*.0015))), ratio=scale/orbitScale;
 orbitX=p.x-OC[0]-(p.x-OC[0]-orbitX)*ratio;orbitY=p.y-OC[1]-(p.y-OC[1]-orbitY)*ratio;
 orbitScale=scale;$('#orbitZoom').value=scale;orbitTransform()
},{passive:false});
document.addEventListener('pointerdown',e=>{
 if(e.button!==0||!e.target.closest('#orbit svg'))return;
 orbitDrag={active:true,at:svgPosition(e),id:e.target.closest('g[data-id]')?.dataset.id,x:orbitX,y:orbitY,moved:false,pointer:e.pointerId}
});
document.addEventListener('pointermove',e=>{
 const d=orbitDrag;
 if(!d?.active||d.pointer!==e.pointerId)return;
 const p=svgPosition(e);if(!p)return;
 const dx=p.x-d.at.x,dy=p.y-d.at.y;
 if(Math.hypot(dx,dy)>4)d.moved=true;
 if(!d.moved)return;
 if(d.id){const node=$('#orbit g[data-id="'+d.id+'"]');node?.setAttribute('transform',`translate(${dx/orbitScale} ${dy/orbitScale})`)}
 else {orbitX=d.x+dx;orbitY=d.y+dy;orbitTransform()}
});
function endOrbitDrag(e){
 const d=orbitDrag;
 if(!d?.active||d.pointer!==e.pointerId)return;
 d.active=false;
 const p=svgPosition(e);
 if(d.id&&d.moved&&p){
  const v=orbitCache.points.find(v=>v.r.c===d.id);
  if(v)orbitPins.set(d.id,[v.x+(p.x-d.at.x)/orbitScale,v.y+(p.y-d.at.y)/orbitScale]);
 }
 if(d.moved)paintOrbit();
 setTimeout(()=>{if(orbitDrag===d)orbitDrag=null},50)
}
document.addEventListener('pointerup',endOrbitDrag);
document.addEventListener('pointercancel',endOrbitDrag);
document.addEventListener('click',e=>{
 const button=e.target.closest('.orbitCenter,.orbitReset');
 if(!button)return;
 orbitX=orbitY=0;orbitScale=1;$('#orbitZoom').value=1;
 if(button.classList.contains('orbitReset')){orbitPins.clear();orbitPeer=''}
 paintOrbit()
});
document.addEventListener('change',e=>{
 const {id,value,checked}=e.target;
 if(id==='orbitMode')orbitMode=value;
 else if(id==='orbitLimit')orbitLimit=+value;
 else if(id==='orbitLabels')orbitLabels=checked;
 else return;
 paintOrbit()
});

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
  const picker = cardMode === 'friend' ? '<div class="row center xtabs">'+reportPicker()+'</div>' : '';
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
  if(action==='generateReport'){reportRunKey=reportKey();load();return true}
  if(action==='stopReport'){reportRunKey='';load(true);return true}
  if (action.startsWith('card-')) {
    reportRunKey='';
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
    reportRunKey='';load()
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
  if (['Enter',' '].includes(e.key) && e.target.matches('#orbit g[data-id]')) {
    e.preventDefault();
    e.stopImmediatePropagation();
    orbitPeer=e.target.dataset.id;
    paintOrbit();
    $('#orbitFocus button')?.focus()
  }
},true);
