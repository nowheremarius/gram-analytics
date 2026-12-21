'use strict';
const charts = new WeakMap();
const colors = ['var(--accent)', 'var(--muted)', 'var(--fg)', 'var(--warning)'];

function chart(labels, sets, names, bars = false, calendar = false) {
  if (!labels.length || !sets.length) return emptyList();
  const group = calendar && labels.length > 120 ? (labels.length > 730 ? 'month' : 'week') : '';
  const input = JSON.stringify({
    labels,
    sets,
    names,
    bars,
    group
  });
  return '<div class="series" data-series="' + esc(input) + '"></div>'
}

function mountCharts() {
  for (const box of all('[data-series]')) {
    const state = JSON.parse(box.dataset.series);
    delete box.dataset.series;
    state.raw = {
      labels: state.labels,
      sets: state.sets
    };
    state.hide = new Set();
    setGrouping(state, state.group);
    charts.set(box, state);
    drawSeries(box)
  }
}

function setGrouping(state, group) {
  const {
    raw
  } = state;
  state.group = group;
  state.labels = [];
  state.sets = raw.sets.map(() => []);
  let start = 0;
  while (start < raw.labels.length) {
    let end = start + 1;
    if (group === 'week') end = Math.min(start + 7, raw.labels.length);
    if (group === 'month') {
      while (end < raw.labels.length && raw.labels[end].slice(0, 7) === raw.labels[start].slice(0, 7)) end++
    }
    const last = end - 1;
    state.labels.push(displayDate(raw.labels[start]) + (last === start ? '' : ' – ' + displayDate(raw.labels[last])));
    raw.sets.forEach((values, j) => {
      let total = 0;
      for (let i = start; i < end; i++) total += values[i];
      state.sets[j].push(total)
    });
    start = end
  }
  state.lo = 0;
  state.hi = state.labels.length
}

function drawSeries(box) {
  const state = charts.get(box);
  const {
    lo,
    hi,
    labels,
    sets,
    names,
    hide
  } = state;
  const n = hi - lo,
    step = 1000 / n,
    bars = state.bars || n === 1;
  const visible = sets.map((_, i) => i).filter(i => !hide.has(i));
  const peak = Math.max(1, ...visible.map(j => Math.max(...sets[j].slice(lo, hi))));
  const power = 10 ** Math.floor(Math.log10(peak / 4));
  const tick = Math.max(1, Math.ceil(peak / (4 * power)) * power);
  const max = 4 * tick;
  const x = i => ((i - lo + .5) * step).toFixed(2),
    y = v => (193 - 186 * v / max).toFixed(2);
  Object.assign(state, {
    x,
    y,
    visible
  });
  const ticks = [4, 3, 2, 1, 0];
  let svg = ticks.map(i => `<path d="M0 ${y(tick*i)}H1000" stroke="var(--line)" stroke-dasharray="${i?'3 5':'none'}"/>`).join(
    '');
  for (const [index, j] of visible.entries()) {
    const values = sets[j].slice(lo, hi),
      color = colors[j % 4];
    if (bars) {
      const width = step * .78 / visible.length;
      svg += values.map((v, i) =>
        `<rect x="${step*(i+.11)+width*index}" width="${width*.94}" y="${y(v)}" height="${193-y(v)}" fill="${color}" rx="${Math.min(3,width/4)}"/>`
        ).join('')
    } else {
      const points = values.map((v, i) => x(i + lo) + ',' + y(v)).join(' ');
      svg +=
        `<polyline points="${points}" fill="none" stroke="${color}" stroke-width="1.8" stroke-linejoin="round" stroke-dasharray="${['none','6 4','2 3','9 4'][j]}" vector-effect="non-scaling-stroke"/>`
    }
  }
  const legend = names.map((name, j) =>
    `<button data-line="${j}" aria-pressed="${!hide.has(j)}"><i style="border-color:${colors[j%4]};border-top-style:${j&&!bars?'dashed':'solid'}"></i>${esc(name)}</button>`
    ).join('');
  const reset = T('Сбросить масштаб', 'Reset zoom'),
    full = T('На весь экран', 'Expand chart'),
    close = T('Свернуть', 'Collapse');
  const zoomed = n !== labels.length;
  const instructions = T('Выделите интервал мышью. Стрелки показывают значения.',
    'Drag to zoom. Use arrow keys to inspect values.');
  const groups = state.raw.labels.length > 120 && /^\d{4}-\d\d-\d\d$/.test(state.raw.labels[0]) ?
    '<select aria-label="' + T('Группировка', 'Grouping') + '">' + opt('', T('Дни', 'Days'), state.group) + opt('week', T(
      '7 дней', '7 days'), state.group) + opt('month', T('Месяцы', 'Months'), state.group) + '</select>' : '';
  const controls =
    `<div class="legend">${legend}<div class="row">${groups}<button data-plot="reset" title="${reset}" aria-label="${reset}" ${zoomed?'':'disabled'}>1:1</button><button data-plot="full" aria-label="${box.opened?close:full}" title="${box.opened?close:full}">${icons[box.opened?'x':'arrow-up-right']}</button></div></div>`;
  const axis = [...new Set([lo, Math.floor((lo + hi - 1) / 2), hi - 1])];
  box.innerHTML = controls + `<div class="plot">
 ${ticks.map(i=>`<span class="yt" style="top:${100*y(i*tick)/197}%">${fmt(i*tick)}</span>`).join('')}
 <div class="field" tabindex="0" aria-label="${instructions}" title="${instructions}">
 <svg class="chart" viewBox="0 0 1000 197" preserveAspectRatio="none">${svg}</svg>
 <div class="rangeMark" hidden></div><div class="guide" hidden></div><output hidden></output>
 </div></div><div class="axis">${axis.map(i=>'<span>'+esc(labels[i])+'</span>').join('')}</div>`;
  const field = box.querySelector('.field'),
    guide = field.querySelector('.guide'),
    range = field.querySelector('.rangeMark'),
    tip = field.querySelector('output');
  let start = null,
    at = lo,
    bounds;

  function point(i) {
    at = i;
    const left = x(i) / 10;
    guide.hidden = tip.hidden = false;
    guide.style.left = left + '%';
    guide.innerHTML = visible.map(j => `<b style="top:${100*y(sets[j][i])/197}%;background:${colors[j]}"></b>`).join('');
    tip.innerHTML = esc(labels[i]) + '<br>' + visible.map(j => esc(names[j]) + ' · ' + fmt(sets[j][i])).join('<br>');
    tip.style.left = left + '%';
    tip.style.transform = left > 50 ? 'translateX(-100%)' : 'none'
  }

  function pick(e) {
    bounds ??= field.getBoundingClientRect();
    return lo + Math.max(0, Math.min(n - 1, Math.floor((e.clientX - bounds.left) / bounds.width * n)))
  }
  field.onpointerenter = () => {
    bounds = field.getBoundingClientRect()
  };
  field.onpointermove = e => {
    const i = pick(e);
    if (i !== at || tip.hidden) point(i);
    if (start != null) {
      range.hidden = false;
      range.style.left = (Math.min(i, start) - lo) * 100 / n + '%';
      range.style.width = (Math.abs(i - start) + 1) * 100 / n + '%'
    }
  };
  field.onpointerdown = e => {
    if (e.button !== 0) return;
    bounds = field.getBoundingClientRect();
    start = pick(e);
    field.setPointerCapture(e.pointerId);
    point(start)
  };
  field.onpointerup = e => {
    const i = pick(e);
    if (start != null && Math.abs(start - i) >= 1) {
      state.lo = Math.min(start, i);
      state.hi = Math.max(start, i) + 1;
      redraw()
    }
    start = null;
    range.hidden = true
  };
  field.onpointercancel = () => {
    start = null;
    range.hidden = true
  };
  field.onpointerleave = field.onblur = () => {
    guide.hidden = tip.hidden = true;
    bounds = null
  };
  field.onkeydown = e => {
    if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
      e.preventDefault();
      point(Math.max(lo, Math.min(hi - 1, at + (e.key === 'ArrowLeft' ? -1 : 1))))
    }
  };

  function redraw() {
    box.classList.add('zoom');
    drawSeries(box)
  }
  box.onchange = e => {
    if (e.target.matches('select')) {
      setGrouping(state, e.target.value);
      redraw();
      box.querySelector('select').focus({
        preventScroll: true
      })
    }
  };
  box.onclick = e => {
    const button = e.target.closest('button');
    if (!button) return;
    const {
      plot,
      line
    } = button.dataset;
    if (plot === 'reset') {
      state.lo = 0;
      state.hi = labels.length
    }
    if (plot === 'full') {
      if (box.opened) {
        if(document.fullscreenElement===box) document.exitFullscreen?.().catch(()=>{});
        box.closest('dialog').close();
        return
      }
      const heading = box.closest('article')?.querySelector('h2')?.textContent;
      const placeholder = document.createComment('chart');
      box.replaceWith(placeholder);
      box.opened = true;
      modal(heading || T('График', 'Chart'), '<div id="chartHost"></div>');
      $('#chartHost').append(box);
      // The modal stays as an in-window fallback when WebView denies fullscreen.
      let native=false;
      const changed=()=>{
        if(document.fullscreenElement===box)native=true;
        else if(native&&box.opened)box.closest('dialog')?.close();
      };
      document.addEventListener('fullscreenchange',changed);
      if(box.requestFullscreen)box.requestFullscreen().then(changed,()=>{});

      $('dialog').addEventListener('close', () => {
        document.removeEventListener('fullscreenchange',changed);
        if(document.fullscreenElement===box)document.exitFullscreen?.().catch(()=>{});
        box.opened = false;
        placeholder.replaceWith(box);
        redraw();
        box.querySelector('[data-plot=full]').focus({
          preventScroll: true
        })
      }, {
        once: true
      })
    }
    if (line != null) {
      if (hide.has(+line)) hide.delete(+line);
      else if (visible.length > 1) hide.add(+line);
      else return
    }
    redraw();
    box.querySelector(plot ? '[data-plot="' + plot + '"]' : '[data-line="' + line + '"]')?.focus({
      preventScroll: true
    })
  }
}
