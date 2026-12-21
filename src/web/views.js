'use strict';
const views = new Map(),
  positions = new Map(),
  formats = new Map();
let currentKey = '',
  loadingKey = '',
  pendingTimer, portraitFrame, pulseTimer, navVersion = '';

function remember(map, key, value, max) {
  map.delete(key);
  map.set(key, value);
  while (map.size > max) map.delete(map.keys().next().value)
}

function localFormat(type, options) {
  const key = cfg.lang + type;
  if (!formats.has(key)) {
    const lang = T('ru-RU', type === 'number' ? 'en-US' : 'en-GB');
    formats.set(key, type === 'number' ? new Intl.NumberFormat(lang, options) : new Intl.DateTimeFormat(lang, options))
  }
  return formats.get(key)
}

function queuePortraits() {
  if (!portraitFrame && !document.hidden) {
    portraitFrame = requestAnimationFrame(() => {
      portraitFrame = 0;
      visiblePortraits()
    })
  }
}
document.addEventListener('scroll', queuePortraits, {
  capture: true,
  passive: true
});
window.addEventListener('resize', queuePortraits);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    if(a&&!privacy){exd.send({op:'visiblePhotos',a,codes:[]});lastWanted=''}
    stopRace();
    clearTimeout(pulseTimer)
  } else {
    queuePortraits();
    schedulePulse()
  }
});

function schedulePulse() {
  clearTimeout(pulseTimer);
  if (page !== 20 || c || document.hidden) return;
  pulseTimer = setTimeout(() => {
    if (!pendingView && !$('dialog').open) load();
    else schedulePulse()
  }, 15000)
}

function paintNav() {
  const nav = $('nav');
  const version = JSON.stringify([cfg.lang, R.basic, R.navigation, skin.compact]);
  if (version !== navVersion) {
    const top = nav.scrollTop;
    const changedGroups = navVersion && navVersion !== version;
    nav.innerHTML = sidebarHTML();
    nav.classList.toggle('unfold', !!changedGroups);
    if (changedGroups) setTimeout(() => nav.classList.remove('unfold'), 220);
    navVersion = version;
    nav.scrollTop = top
  }
  for (const button of nav.querySelectorAll('[data-act^=nav]')) {
    const active = button.dataset.act === 'nav' + page;
    button.classList.toggle('on', active);
    if (active) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current')
  }
}

function storeView(r) {
  if (!r.data || !r.seq || r.firstSetup || r.health || page === 8 || page === 20 || importing(syncState) || !r.a) return;
  const size = JSON.stringify(r).length * 2;
  if (size > 3145728) return;
  remember(views, currentKey, {
    r,
    size,
    time: Date.now()
  }, 22);
  let used = 0;
  for (const [key, item] of [...views].reverse()) {
    used += item.size;
    if (used > 14 * 1024 * 1024) views.delete(key)
  }
}

function restorePosition() {
  const saved = positions.get(currentKey);
  if (!saved || trail.target) return;
  $('section').scrollTop = saved.y;
  if ($('.table')) {
    $('.table').scrollTop = saved.table;
    $('.table').onscroll?.()
  }
}

function load(fresh = false, factForecast = false, keepListFilter = false) {
  const request = {
    other: page === 19 ? compareRange : null,
    photoOwner,
    factForecast,
    page: pages[page],
    c,
    scope: effectiveScope()
  };
  if(page===7&&!c){request.reportMode=reportRunKey===reportKey()?cardMode:'menu';request.reportPeer=request.reportMode==='friend'?friend:''}
  const key = JSON.stringify([a, privacy,request.reportMode||'',request.reportPeer||'', groupFilter(), dates(), request.page, c, request.scope, request.other, request.factForecast]);
  if (!fresh && !verifyOnce && pendingView && loadingKey === key) return;
  const box = $('section'),
    changed = R && (R.a !== a || trail.current && trail.current.privacy !== privacy);
  if (changed || fresh || verifyOnce || importing(syncState)) views.clear();
  if (changed) {
    $('#navFind').value = '';
    positions.clear();
    clearTrail();
    currentKey = '';
    $('#sync').hidden = true;
    $('#toast').hidden = true;
    $('dialog').close();
    $('dialog').replaceChildren();
    $('header').replaceChildren();
    $('header').lastMarkup = null;
    $('nav').replaceChildren();
    navVersion = '';
    $('.foot').replaceChildren()
  }
  if (currentKey && !pendingView && !changed) {
    remember(positions, currentKey, {
      y: box.scrollTop,
      table: $('.table')?.scrollTop || 0,
      find: $('#find')?.value || '',
      filter: $('#filter')?.value || '',
      sort: $('#sort')?.value || '',
      desc: trail.current?.desc ?? desc
    }, 50)
  }
  rememberView();
  stopRace();
  clearTimeout(pulseTimer);
  $('#tip').hidden = true;
  const id = ++seq;
  const old = currentKey;
  currentKey = loadingKey = key;
  const pos = positions.get(key);
  if (pos?.sort && !trail.target && !c && old !== key && !keepListFilter)({
    find,
    filter,
    sort,
    desc
  } = pos);
  clearTimeout(pendingTimer);
  clearTimeout(viewTimer);
  const hit = views.get(key);
  const reuse = hit && Date.now() - hit.time < 60000 && !verifyOnce;
  const keep = old === key && R && !changed && box.querySelector('article') && !box.querySelector('.skeleton');
  if (reuse) {
    // Reuse only after the backend validates this view in the current snapshot.
    remember(views,key,hit,22);
    request.known=hit.r.fingerprint
  }
  {
    pendingView = id;
    if (R && !changed) shell();
    else {
      $('.logo').innerHTML = icons['chart-column'];
      $('nav').innerHTML = basicPages.map(i => btn('nav' + i, title(i), navIcons[i], i === page ? 'on' : '')).join('');
      navVersion = '';
    }
    if (!keep) {
      box.replaceChildren();
      box.scrollTop = 0
    }
    box.setAttribute('aria-busy', 'true');
    trailButtons();
    const skeleton = () => {
      if (pendingView !== id || keep) return;
      if(page===7&&!c){box.innerHTML=reportMenu()+'<article role="status">'+(request.reportMode==='menu'?T('Загрузка параметров…','Loading options…'):T('Рассчитываем статистику…','Calculating statistics…')+btn('stopReport',T('Отменить','Cancel')))+'</article>';return}
      const shape=c?'profile':({0:'overview',1:'overview',3:'list',4:'chart',5:'overview',6:'facts',8:'settings',9:'profile',
        10:'chart',11:'ranking',12:'map',13:'list',14:'facts',15:'settings',16:'chart',17:'facts',18:'profile',19:'overview',20:'overview',21:'facts'})[page]||'list';
      const samples={overview:'<div class="grid metrics">'+'<i></i>'.repeat(4)+'</div><i class="chart"></i>',
        chart:'<i class="toolbar"></i><i class="chart"></i>',list:'<i class="toolbar"></i>'+'<i class="rowStub"></i>'.repeat(6),
        facts:'<i class="toolbar"></i>'+'<i class="cardStub"></i>'.repeat(3),settings:'<div class="prefsStub"><i></i><div>'+'<i class="rowStub"></i>'.repeat(5)+'</div></div>',
        profile:'<i class="profileStub"></i><div class="grid metrics">'+'<i></i>'.repeat(3)+'</div><i class="chart"></i>',
        ranking:'<i class="toolbar"></i>'+Array.from({length:6},(_,i)=>'<i class="barStub" style="width:'+(96-i*10)+'%"></i>').join(''),
        map:'<i class="toolbar"></i><i class="mapStub"></i>'};
      box.innerHTML='<div class="skeleton" role="status" aria-label="'+T('Загрузка','Loading')+'"><h1>'+esc(c?T('Профиль','Profile'):title(page))+'</h1>'+samples[shape]+'</div>'
    };
    if (!R || changed) skeleton();
    else pendingTimer = setTimeout(skeleton, 110)
  }
  viewTimer = setTimeout(() => {
    if (loadingKey === key && seq === id) {msg('stopView',{seq:id});reply({seq:id,error:'TimeoutError'})}
  }, page===7?60000:120000);
  msg('view', {
    ...request,
    seq: id,
    verify: verifyOnce,
    authorsOnly: true,
    fresh: !!fresh
  });
  verifyOnce = false
}
window.addEventListener('pagehide', () => {
  clearTimeout(pendingTimer);
  clearTimeout(pulseTimer);
  clearTimeout(viewTimer);
  clearTimeout(timer);
  stopRace();
  cancelAnimationFrame(portraitFrame);
  cancelAnimationFrame(syncFrame);
  views.clear();
  positions.clear();
  photos.clear();
  portraitObserver?.disconnect(); portraitMutations.disconnect();
  availablePhotos.clear()
})

let previousScreen = '',
  previousValues = [];

function enhancePage() {
  const section = $('section'),
    screen = [a, privacy, page, c].join('|');
  section.dataset.page = pages[page];
  section.classList.toggle('enter', previousScreen !== screen);
  const labels = {
    account: T('Аккаунт', 'Account'),
    period: T('Период', 'Period'),
    lang: T('Язык', 'Language'),
    sort: T('Сортировка', 'Sort by'),
    filter: T('Фильтр', 'Filter'),
    year: T('Год', 'Year'),
    calAt: T('Дата', 'Date'),
    speedMode: T('Скорость', 'Speed'),
    forgetScope: T('Область', 'Scope')
  };
  for (const [id, name] of Object.entries(labels)) $('#' + id)?.setAttribute('aria-label', name);
  for (const el of all('section [data-id]:not(button),[data-sort]:not([data-sort=""])')) {
    el.tabIndex = 0;
    el.setAttribute('role', 'button')
  }
  for (const el of all('button[title]:not([aria-label])'))
    if (!el.textContent.trim()) el.setAttribute('aria-label', el.title);
  mountCharts();
  const cards = all('.metrics article[data-value]');
  if (previousScreen === screen && document.documentElement.dataset.motion === 'full' && !matchMedia(
      '(prefers-reduced-motion:reduce)').matches) {
    cards.forEach((card, i) => {
      const from = previousValues[i],
        to = Number(card.dataset.value);
      if (!Number.isFinite(from) || from === to) return;
      const el = card.querySelector('.metric'),
        start = performance.now();

      function animate(now) {
        if (!el.isConnected) return;
        const p = Math.min(1, (now - start) / 300);
        el.textContent = fmt(p >= 1 ? to : Math.round(to + (from - to) * (1 - p) ** 3));
        if (p < 1) requestAnimationFrame(animate)
      }
      requestAnimationFrame(animate)
    })
  }
  previousScreen = screen;
  previousValues = cards.map(el => Number(el.dataset.value))
}
document.addEventListener('keydown', e => {
  if (e.target.matches('[data-sort],[data-id]:not(button):not(g),article[data-act]') && ['Enter', ' '].includes(e.key)) {
    e.preventDefault();
    e.target.click()
  }
});
document.addEventListener('input', e => {
  if (e.target.id === 'navFind' && R && R.a === a) {
    navVersion = '';
    paintNav()
  }
});
document.addEventListener('keydown', e => {
  if (e.target.id !== 'navFind' || !R || R.a !== a) return;
  if (e.key === 'Escape') {
    e.target.value = '';
    navVersion = '';
    paintNav()
  }
  if (e.key === 'Enter') $('nav [data-act^=nav]')?.click()
});

function spark(values) {
  if (values.length < 2) return '';
  const max = Math.max(1, ...values);
  const points = values.map((v, i) => Math.round(i * 100 / (values.length - 1)) + ',' + Math.round(25 - v / max * 22)).join(
  ' ');
  return `<svg aria-hidden="true" class="spark" viewBox="0 0 100 28" preserveAspectRatio="none"><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`
}

function metrics() {
  const keys = dateList(D.lo, D.hi).slice(-28);
  const names = [T('Всего сообщений', 'Total messages'), sent(), inc(), T('В среднем за день', 'Daily average')];
  const counts = d => [d.total, d.sent, d.total - d.sent, d.total / D.days];
  const previous = D.prev && counts(D.prev);
  const details = T(
    'По локальной истории. Сравнение с предыдущим периодом той же длины. Линия за последние 28 дней или меньше.',
    'Local history vs. preceding equal period. Line covers up to 28 days.');
  const cards = counts(D).map((v, i) => {
    const delta = previous ? v - previous[i] : null;
    const values = keys.map(day => {
      const [s, r] = D.daily[day] || [0, 0];
      return i === 1 ? s : i === 2 ? r : s + r
    });
    if (i === 3)
      for (let j = values.length - 1; j >= 0; j--) {
        const sample = values.slice(Math.max(0, j - 6), j + 1);
        values[j] = sample.reduce((a, b) => a + b, 0) / sample.length
      }
    const icon = ['messages-square', 'arrow-up-right', 'arrow-down-left', 'activity'][i];
    const note = i === 3 ? T('Все дни периода, включая пустые. Линия показывает среднее за последние 1–7 дней. ',
      'Includes inactive days. Line shows trailing means over 1–7 days. ') : '';
    const label = previous ? (delta > 0 ? '+' : '') + fmt(delta) + (previous[i] ? ' · ' + change(v, previous[i]) : '') : T(
      'Без сравнения', 'No comparison');
    const link = !c && (!R.basic || basicPages.includes(4)) ? ' role="button" tabindex="0" data-act="nav' + (i === 3 ? 4 :
      1) + '"' : '';
    return `<article${link} data-value="${v}" title="${note+details}"><div class="between muted">${names[i]}${icons[icon]}</div>
  <div class="metric">${fmt(v)}</div><div class="between"><small>${label}</small>${spark(values)}</div></article>`
  });
  return grid(cards.join(''), 'metrics')
}
