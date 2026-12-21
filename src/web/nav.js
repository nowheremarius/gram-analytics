'use strict';
const sideGroups = [[0, 20, 1, 3, 4, 5, 6, 19, 18], [9, 10, 11, 12, 13, 16, 21, 17], [14, 7], [15, 8]];
const sideLabels = () => [T('Статистика', 'Statistics'), T('Общение и история', 'People and history'), T('Итоги', 'Highlights'),
  T('Система', 'System')];
const sideDefault = () => ({
  order: sideGroups.flat(),
  hidden: [],
  pinned: [],
  folded: []
});

function currentNavigation() {
  const n=R.navigation || sideDefault();
  const migrate=ids=>[...new Set(ids.map(id=>id===2?3:id))];
  const pinned=migrate(n.pinned);
  const hasLegacy=n.order.includes(2);
  const bothHidden=n.hidden.includes(3)&&(!hasLegacy||n.hidden.includes(2));
  const hidden=n.hidden.filter(id=>id!==2&&id!==3);
  if(bothHidden&&!pinned.includes(3))hidden.push(3);
  return {...n,order:migrate(n.order),pinned,hidden};
}

function sidebarHTML() {
  const layout = currentNavigation(),
    visible = layout.order.filter(i => !layout.hidden.includes(i));
  const item = i => '<button title="' + esc(title(i)) + '" data-act="nav' + i + '" class="' + (i === page ? 'on' : '') + '">' +
    icons[navIcons[i]] + '<span>' + esc(title(i)) + '</span></button>';
  if ($('#navFind').value) {
    return (R.basic ? basicPages : visible).filter(i => title(i).toLowerCase().includes($('#navFind').value.toLowerCase())).map(
      item).join('') || emptyList()
  }
  const pins = visible.filter(i => layout.pinned.includes(i)).map(item).join('');
  if (R.basic) return basicPages.map(item).join('');
  return (pins ? '<small class="pinHeading">' + T('Избранное', 'Favorites') + '</small>' + pins : '') + sideLabels().map((label,
      g) => {
      const rows = visible.filter(i => sideGroups[g].includes(i) && !layout.pinned.includes(i));
      if (!rows.length) return '';
      const folded = layout.folded.includes(g);
      return '<button class="navHeading" aria-expanded="' + !folded + '" title="' + esc(label) + '" data-act="sideFold' + g +
        '">' + (folded ? '▸' : '▾') + '<span>' + esc(label) + '</span></button>' + (folded ? '' : rows.map(item).join(''));
    }).join('') + '<button data-act="sideEdit" title="' + T('Настроить меню', 'Customize menu') + '">' + icons['settings-2'] +
    '<span>' + T('Настроить меню', 'Customize menu') + '</span></button>';
}

function sideEditor(layout) {
  const rows = layout.order.map(i => '<div class="item" draggable="true" data-side="' + i + '"><div class="grow">' + ([0, 8]
      .includes(i) ? esc(title(i)) : check('sideShow', i, title(i), !layout.hidden.includes(i))) + '</div>' +
    check('sidePin', i, T('Закрепить', 'Pin'), layout.pinned.includes(i)) + btn('sideUp' + i, '↑', '', '', T('Выше',
      'Move up')) + btn('sideDown' + i, '↓', '', '', T('Ниже', 'Move down')) + '</div>');
  modal(T('Боковая панель', 'Sidebar'), '<p>' + T(
      'Стрелками можно менять порядок разделов внутри группы. Закреплённые разделы всегда сверху.',
      'Use the arrows to reorder pages within a group. Pinned pages stay at the top.') + '</p><div id="sideRows">' + rows
    .join('') + '</div>', btn('sideReset', T('Сбросить', 'Reset')) + btn('sideSave', T('Сохранить', 'Save'), 'check',
      'primary'));
  const box = $('#sideRows');
  let source;
  box.ondragstart = e => {
    source = e.target.closest('[data-side]');
    source.classList.add('dragging');
    e.dataTransfer.setData('text/plain', source.dataset.side)
  };
  box.ondragend = () => {
    source?.classList.remove('dragging');
    source = null
  };
  box.ondragover = e => {
    if (source) e.preventDefault()
  };
  box.ondrop = e => {
    e.preventDefault();
    const row = e.target.closest('[data-side]');
    if (!row || !source || source === row) return;
    const pinned = el => el.querySelector('[data-group=sidePin]').checked;
    const group = el => sideGroups.findIndex(g => g.includes(Number(el.dataset.side)));
    if (pinned(row) !== pinned(source) || !pinned(row) && group(row) !== group(source)) return;
    const bounds = row.getBoundingClientRect();
    row[e.clientY > bounds.top + bounds.height / 2 ? 'after' : 'before'](source)
  };
  box.dataset.folded = JSON.stringify(layout.folded);
  box.onchange = e => {
    const row = e.target.closest('[data-side]'),
      show = row.querySelector('[data-group=sideShow]'),
      pin = row.querySelector('[data-group=sidePin]');
    if (show && pin.checked && !show.checked) {
      if (e.target === pin) show.checked = true;
      else pin.checked = false
    }
  };
}

function sidebarAction(x) {
  if (!x.startsWith('side')) return false;
  const layout = currentNavigation();
  if (x === 'sideEdit') sideEditor(layout);
  else if (x === 'sideReset') sideEditor(sideDefault());
  else if (x.startsWith('sideFold')) {
    const g = Number(x.slice(8)),
      folded = layout.folded.includes(g) ? layout.folded.filter(i => i !== g) : layout.folded.concat(g);
    msg('navigation', {
      layout: {
        ...layout,
        folded
      }
    });
  } else if (x === 'sideSave') {
    const order = [...document.querySelectorAll('#sideRows [data-side]')].map(el => Number(el.dataset.side));
    const shown = [0, 8, ...selected('sideShow').map(Number)];
    const next = {
      order,
      hidden: order.filter(i => !shown.includes(i)),
      pinned: selected('sidePin').map(Number),
      folded: JSON.parse($('#sideRows').dataset.folded)
    };
    $('dialog').close();
    msg('navigation', {
      layout: next
    });
  } else if (/^side(Up|Down)/.test(x)) {
    const id = Number(x.match(/[0-9]+$/)[0]),
      el = $('[data-side="' + id + '"]'),
      up = x.startsWith('sideUp');
    const pin = row => row.querySelector('[data-group=sidePin]').checked,
      group = sideGroups.find(ids => ids.includes(id));
    let other = el;
    while ((other = up ? other.previousElementSibling : other.nextElementSibling)) {
      if (pin(el) !== pin(other) || (!pin(el) && !group.includes(Number(other.dataset.side)))) continue;
      if (up) other.before(el);
      else other.after(el);
      el.scrollIntoView({
        block: 'nearest'
      });
      break
    }
  }
  return true
}

// Keep navigation transient. Never serialize searches or peer IDs.
const trail = {
  past: [],
  future: [],
  current: null,
  target: null
};

function clearTrail() {
  trail.past.length = trail.future.length = 0;
  trail.current = trail.target = null;
}

function routeState() {
  return {
    a,
    privacy,
    page,
    c,
    period,
    year,
    from,
    until,
    scope,
    currentGroup,
    compareRange,
    cardMode,
    friend,
    pastDay,
    filter,
    find,
    sort,
    desc,
    slide,
    socialView,
    selectedPeers: [...selectedPeers]
  };
}

function trailButtons() {
  $('#trail').innerHTML = [['trailBack', T('Назад', 'Back'), 'chevron-left', trail.past], ['trailNext', T('Вперёд', 'Forward'),
      'chevron-right', trail.future]]
    .map(([action, label, icon, list]) => '<button data-act="' + action + '" aria-label="' + label + '" title="' + label +
      '" ' + (list.length && !pendingView ? '' : 'disabled') + '>' + icons[icon] + '</button>').join('');
}

function rememberView() {
  if (trail.current && (trail.current.a !== a || trail.current.privacy !== privacy)) clearTrail();
  if (trail.current && !pendingView) {
    Object.assign(trail.current, {
      top: $('section').scrollTop,
      table: $('.table')?.scrollTop || 0,
      find: $('#find')?.value || '',
      sort: $('#sort')?.value || trail.current.sort,
      filter: $('#filter')?.value || ''
    });
    const next = routeState();
    if (!trail.target && ['page', 'c', 'period', 'year', 'from', 'until', 'scope', 'currentGroup', 'cardMode', 'pastDay'].some(
        k => trail.current[k] !== next[k])) {
      trail.past.push(trail.current);
      if (trail.past.length > 50) trail.past.shift();
      trail.future.length = 0;
    }
  }
}

function trailGo(back) {
  const src = back ? trail.past : trail.future,
    dst = back ? trail.future : trail.past;
  if (!src.length || pendingView || !trail.current) return;
  const target = src.pop();
  if (target.a !== a || target.privacy !== privacy) {
    clearTrail();
    trailButtons();
    return
  }
  dst.push(trail.current);
  trail.target = target;
  reset();
  ({
    page,
    c,
    period,
    year,
    from,
    until,
    scope,
    currentGroup,
    compareRange,
    cardMode,
    friend,
    pastDay,
    filter,
    find,
    sort,
    desc,
    slide,
    socialView,
    selectedPeers
  } = target);
  if (currentGroup && !R.groups?.some(g => g.uid === currentGroup)) currentGroup = '';
  load();
}

function trailReady() {
  if (trail.current && (trail.current.a !== a || trail.current.privacy !== privacy)) clearTrail();
  const target = trail.target;
  trail.target = null;
  trail.current = routeState();
  if (target) {
    const box = $('.table');
    if (box) {
      box.scrollTop = target.table;
      box.onscroll?.()
    }
    $('section').scrollTop = target.top;
  }
  trailButtons();
}

const releaseVersion = '2.0.0';

function releaseContent() {
  const lines = [
  T('Готовые сводки используются при повторном открытии.', 'Saved summaries are reused on reopen.'),
  T('Прогресс достижений сохраняется между запусками.', 'Achievement progress is saved across sessions.'),
  T('При переходе на другую вкладку предыдущий запрос отменяется.', 'Switching tabs cancels the previous request.'),
  T('Проверку базы можно остановить.', 'Database checks can be cancelled.'),
  T('Ускорена загрузка видимых фотографий.', 'Visible profile photos load faster.')
 ];
  return '<div class="stack" id="releaseNotes">' + lines.map(t => '<p>' + esc(t) + '</p>').join('') + '</div>';
}
