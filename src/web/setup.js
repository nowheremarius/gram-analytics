const basicPages = [0, 1, 2, 4, 5, 8, 15];
const setupSeen = new Set();

function modeLabel(mode) {
  return ({
    full: T('Полный', 'Full'),
    personal: T('Персональный', 'Personal'),
    select: T('Выборочный', 'Selective')
  })[mode]
}

function setupDialog() {
  if (privacy || !a) return;
  const p = R.collectionMode,
    cats = ['person', 'group', 'channel', 'bot', 'saved'];
  const select = (id, name, items, v) => '<label class="between">' + name + '<select id="' + id + '">' + items.map(([k, t]) =>
    opt(k, t, v)).join('') + '</select></label>';
  const codes = (id, name) => '<label>' + name + '<input id="' + id + '" placeholder="u123, g456, c789" value="' + esc(p[id]
    .join(', ')) + '"></label>';
  modal(T('Настройка · ', 'Setup · ') + esc(a), '<div id="wizard" class="stack">' +
    select('wLang', T('Язык', 'Language'), [['ru', 'Русский'], ['en', 'English']], cfg.lang) +
    select('wTheme', T('Оформление', 'Theme'), [['dark', T('Монохром', 'Monochrome')], ['graphite', T('Графит', 'Graphite')],
      ['light', T('Светлая', 'Light')]], cfg.theme) +
    select('wColor', T('Акцент', 'Accent'), Object.keys(palette).map((k, i) => [k, T(['Моно', 'Синий', 'Мята', 'Фиолетовый',
      'Персик', 'Роза'][i], k)]), skin.color || 'mono') +
    select('wBasic', T('Меню', 'Menu'), [['1', T('Базовое', 'Basic')], ['0', T('Расширенное', 'Advanced')]], +R.basic) +
    select('wMode', T('Сбор', 'Collection'), ['full', 'personal', 'select'].map(k => [k, modeLabel(k)]), p.mode) +
    '<small id="wHint"></small><div id="wSelect">' + cats.map(k => check('wCats', k, kind(k), p.cats.includes(k))).join('') +
    btn('setupChats', T('Получить список из MawGram', 'List chats from MawGram')) + '<details><summary>' + T(
      'Выбрать из известных чатов', 'Choose known chats') + '</summary><div class="choice" id="wKnown">' + R.chats.map(([id,
      cat, n]) => check('wList', id, (n || id) + ' · ' + id, p.include.includes(id))).join('') + '</div></details>' +
    codes('include', T('Только эти чаты', 'Only these chats')) + codes('omit', T('Исключить', 'Exclude')) +
    check('wExtra', '1', T('Реакции, стикеры и авторы', 'Reactions, stickers and authors'), p.extra) + '</div>' +
    select('wDepth', T('История', 'History'), [['all', T('Всё время', 'All time')], ['range', T('Период', 'Date range')], [
      'new', T('Только новые', 'New only')]], p.depth) +
    '<div id="wDates"><small>' + T('Вне периода новые сообщения не сохраняются',
      'New messages outside this range are skipped') + '</small><input type="date" id="wLo" value="' + esc(p.lo || ago(30)) +
    '"> — <input type="date" id="wHi" value="' + esc(p.hi || ago(0)) + '"></div>' +
    speedPicker(R.mode) + '<small>' + T(
      'Экономный снижает нагрузку, стандартный делает запрос в секунду, быстрый чаще обращается к Telegram. Адаптивный меняет паузу по скорости ответа.',
      'Economy reduces load. Standard requests once a second. Fast requests more often. Adaptive adjusts to response times.'
      ) + '</small><small>' + T('Счётчики и названия чатов хранятся на компьютере. Импорт запускается отдельно.',
      'Counts and chat names stay on this computer. Start import separately.') +
    '</small><b id="wError" role="alert"></b></div>',
    btn('welcome', T('Позже', 'Later')) + btn('saveSetup', T('Сохранить', 'Save'), 'check', 'primary'));
  const parse = id => $('#' + id).value.split(/[,;\s]+/).filter(Boolean);

  function update(e) {
    const m = $('#wMode').value;
    $('#wSelect').hidden = m !== 'select';
    $('#wDates').hidden = $('#wDepth').value !== 'range';
    $('#wHint').textContent = m === 'personal' ? T('Личные чаты целиком, группы только с вашими сообщениями, без каналов.',
      'All private chats, your own group messages and no channels.') : m === 'select' ? T(
      'Без списка чатов будут включены все выбранные категории.', 'An empty list includes every selected category.') : T(
      'Все доступные чаты, включая архив и сообщения участников.',
      'All available chats including the archive and other participants.');
    if (e?.target.dataset.group === 'wList') {
      const ids = new Set(parse('include')),
        box = e.target;
      if (box.checked) ids.add(box.value);
      else ids.delete(box.value);
      $('#include').value = [...ids].join(', ')
    }
    const theme = $('#wTheme').value;
    document.documentElement.className = theme;
    document.documentElement.style.setProperty('--accent', accentFor(theme, $('#wColor').value))
  }
  update();
  $('#wizard').onchange = update;
  $('#include').oninput = () => {
    const ids = new Set(parse('include'));
    for (const box of all('#wKnown input')) box.checked = ids.has(box.value)
  };
  $('dialog').addEventListener('close', () => {
    document.documentElement.className = cfg.theme;
    applySkin(skin)
  }, {
    once: true
  });
  $('#wizard').parentElement.querySelector('[data-act=saveSetup]').onclick = e => {
    e.stopPropagation();
    const val = id => $('#w' + id).value;
    const policy = {
      mode: val('Mode'),
      depth: val('Depth'),
      cats: selected('wCats'),
      lo: val('Lo'),
      hi: val('Hi'),
      include: parse('include'),
      omit: parse('omit'),
      extra: !!selected('wExtra').length
    };
    if (policy.mode !== 'select') Object.assign(policy, {
      cats,
      include: [],
      omit: [],
      extra: true
    });
    if (!policy.cats.length || [...policy.include, ...policy.omit].some(x => !/^([ugc])[1-9]\d{0,14}$/.test(x)) || policy
      .depth === 'range' && (!policy.lo || !policy.hi || policy.lo > policy.hi || policy.hi > ago(0) || policy.lo <
        '2013-01-01')) {
      $('#wError').textContent = T('Проверьте даты, категории и коды чатов', 'Check dates, categories and chat codes');
      return
    }
    const basic = val('Basic') === '1';
    if (basic && !basicPages.includes(page)) {
      page = 0;
      reset()
    }
    msg('setup', {
      policy,
      mode: $('#speedMode').value,
      basic,
      theme: val('Theme'),
      lang: val('Lang'),
      color: val('Color')
    });
    $('dialog').close()
  }
}
