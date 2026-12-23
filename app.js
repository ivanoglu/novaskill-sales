'use strict';

const traffic = [
  { month: 'Июнь', warm: 92, hot: 9 },
  { month: 'Июль', warm: 127, hot: 14 },
  { month: 'Август', warm: 176, hot: 18 }
];
const series = { warm: 'Тёплые контакты', hot: 'Горячие заявки' };
const eveningShare = 64;
const eveningHours = 4;
const funnels = [[100, 64, 18, 7], [100, 82, 61, 43]];
const steps = ['Входящий поток', 'Начали диалог', 'Оформили заказ или внесли деньги', 'Полностью оплатили за 14 дней'];
const peaks = [traffic[2].warm, 420, 690];
const required = 48;
const capacity = 7;
const week = 7;
const minimum = Math.ceil(required / capacity);
const reserves = [10, 20, 30];

const format = (value, digits = 1) => value.toLocaleString('ru-RU', {maximumFractionDigits: digits});
const growth = (value, base) => '+' + format((value / base - 1) * 100) + '%';
function staffing(size, reserve) {
  const hours = size * capacity;
  const five = Math.ceil(size * week / 5);
  return {
    hours, five, six: Math.ceil(size * week / 6),
    total: Math.ceil(five * (100 + reserve) / 100),
    load: required / size, percent: required * 100 / hours,
    gap: hours - required, state: Math.sign(size - minimum) + 1
  };
}

const byId = id => document.getElementById(id);
function restartAnimation(element, name) {
  element.classList.remove(name);
  // Flush the old animation so repeated selections also restart the effect.
  void element.offsetWidth;
  element.classList.add(name);
}

function put(id, value) {
  const element = byId(id);
  if (element.textContent === String(value)) return;
  element.textContent = value;
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    restartAnimation(element, 'value-change');
  }
}
function toggleGroup(id, initial, render) {
  const buttons = [...byId(id).children];
  function select(index) {
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
    render(index);
  }
  buttons.forEach((button, i) => button.onclick = () => select(i));
  select(initial);
  return select;
}

function buildCharts() {
  for (const [key, name] of Object.entries(series)) {
    const limit = key === 'warm' ? 200 : 20;
    put(key + 'Growth', growth(traffic[traffic.length - 1][key], traffic[0][key]));
    const columns = traffic.map(({month, warm, hot}, i) => {
      const value = traffic[i][key];
      const tip = month + ' · ' + warm + ' тёплых · ' + hot + ' горячих';
      return `<button data-index="${i}" aria-label="${tip}">
        <span class="column" style="height:${value * 100 / limit}%"><b>${value}</b></span>
        <span class="month">${month}</span><span class="tip">${tip}</span></button>`;
    }).join('');
    byId('charts').insertAdjacentHTML('beforeend', `<div class="${key}">
      <b><i></i>${name}</b>
      <div class="inline"><strong id="${key}"></strong>в день</div>
      <div class="deltas" id="${key}Delta"></div>
      <div class="plot"><span class="axis"><span>${limit}</span><span>${limit/2}</span><span>0</span></span>${columns}</div></div>`);
  }
}
function renderMonth(index) {
  const current = traffic[index];
  for (const key of Object.keys(series)) {
    put(key, current[key]);
    const delta = base => growth(current[key], traffic[base][key]);
    byId(key + 'Delta').innerHTML = index === 0 ? 'Базовый месяц<br>За май данных нет' :
      index === 1 ? `<b>${delta(0)}</b> к июню<br>Предыдущий месяц` :
      `<b>${delta(1)}</b> к июлю<br><b>${delta(0)}</b> к июню`;
  }
  document.querySelectorAll('.plot button').forEach(button =>
    button.setAttribute('aria-pressed', Number(button.dataset.index) === index));
  put('ratio', current.month + ' · На одну горячую заявку приходится ≈ ' +
    format(current.warm / current.hot, 2) + ' тёплых контакта.');
  const evening = current.warm * eveningShare / 100;
  put('estimate', current.month + ' · ≈ ' + Math.round(evening) + ' за вечер · ' +
    format(evening / eveningHours, 2) + ' в час');
}
buildCharts();
const selectMonth = toggleGroup('months', 2, renderMonth);
document.querySelectorAll('.plot button').forEach(button =>
  button.onclick = () => selectMonth(Number(button.dataset.index)));

function renderFunnel(type) {
  const values = funnels[type];
  const labels = ['Клиентов', 'От входа', 'От прошлого этапа', 'Не пошли дальше'];
  const losses = values.slice(1).map((value, i) => values[i] - value);
  const rows = values.map((value, i) => {
    const metrics = [value, format(100 * value / values[0]) + '%',
      i ? format(100 * value / values[i-1]) + '%' : '—', losses[i] ?? '—'];
    const inset = (100 - value) / 2;
    const bottom = (100 - (values[i+1] ?? value)) / 2;
    return `<div class="stage">
      <div class="shape" style="--top:${inset}%;--bottom:${bottom}%;--step:${i}"></div>
      <b>${steps[i]}</b>
      ${metrics.map((metric, j) => `<div class="${j===3 && metric===Math.max(...losses) ? 'red' : ''}"><small>${labels[j]}</small>${metric}</div>`).join('')}
    </div>`;
  }).join('');
  const worst = losses.indexOf(Math.max(...losses));
  byId('stages').innerHTML = `<div class="stage headings"><span></span>Этап${labels.map(label => '<span>'+label+'</span>').join('')}</div>
    ${rows}<p>Больше всего потерь на переходе «${steps[worst]}» → «${steps[worst+1]}» — ${losses[worst]} из ${values[worst]}.</p>`;
}
toggleGroup('leads', 0, renderFunnel);
put('factor', format(funnels[1][steps.length - 1] / funnels[0][steps.length - 1], 2));

const slider = byId('count');
let reserveIndex;
function renderScenario() {
  const size = Number(slider.value);
  const model = staffing(size, reserves[reserveIndex]);
  slider.style.setProperty('--fill', 100 * (size - slider.min) / (slider.max - slider.min) + '%');
  const {gap, state, percent} = model;
  byId('minus').disabled = size <= Number(slider.min);
  byId('plus').disabled = size >= Number(slider.max);
  put('num', size);
  for (const key of ['six', 'five', 'total']) put(key, model[key]);
  put('hours', model.hours + ' ч');
  put('load', format(model.load, 2) + ' ч');
  put('percent', format(percent) + '%');
  put('gap', (gap < 0 ? 'Дефицит ' : 'Запас ') + Math.abs(gap) + ' ч');
  put('status', ['Дефицит', 'Баланс', 'Резерв'][state]);
  put('advice', [
    'Увеличьте смену минимум до 7 человек. Резерв в штате сам по себе не закрывает нехватку часов в смене.',
    'Минимум покрыт. Оставьте подмену на случай отсутствия менеджера.',
    'Направьте свободные часы на вечернюю очередь. Проверьте фактическую загрузку до расширения.'
  ][state]);
  byId('result').dataset.state = state;
  byId('gauge').style.width = Math.min(100, percent) + '%';
}
const selectReserve = toggleGroup('reserve', 1, index => {
  reserveIndex = index;
  renderScenario();
});
slider.oninput = renderScenario;
byId('minus').onclick = () => { slider.stepDown(); renderScenario(); };
byId('plus').onclick = () => { slider.stepUp(); renderScenario(); };
byId('reset').onclick = () => { slider.value = minimum; selectReserve(1); };

byId('peaks').innerHTML = peaks.map((value, i) => `
  <div class="row">${['Обычный день августа','Средний день запуска','Максимальный пик'][i]}
    <b>${value}${i ? ' · ×' + format(value / peaks[0], 2) : ''}</b></div>
  <div class="track"><div style="width:${100 * value / Math.max(...peaks)}%"></div></div>`).join('');

const dialog = byId('decision');
byId('show').onclick = () => dialog.showModal();
byId('close').onclick = () => dialog.close();
dialog.onclick = event => { if (event.target === dialog) dialog.close(); };
byId('print').onclick = () => window.print();

const menu = byId('menu');
const links = [...byId('links').children];
function setMenu(open) {
  menu.setAttribute('aria-expanded', open);
  byId('links').classList.toggle('open', open);
  if (open) {
    byId('links').scrollTop = 0;
    links[0].focus({preventScroll: true});
  }
}
document.addEventListener('click', event => setMenu(menu.contains(event.target) && menu.getAttribute('aria-expanded') !== 'true'));
byId('links').addEventListener('keydown', event => {
  const index = links.indexOf(event.target);
  if (index < 0 || !['ArrowUp', 'ArrowDown'].includes(event.key)) return;
  event.preventDefault();
  const next = index + (event.key === 'ArrowDown' ? 1 : -1);
  links[(next + links.length) % links.length].focus();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    setMenu(false);
    menu.focus();
  }
});

const sections = links.map(link => document.querySelector(link.hash));
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let selected = null;
let highlighted;
function clearHighlight() {
  if (highlighted) highlighted.classList.remove('section-highlight');
  highlighted = null;
}
let activeIndex;

function activate(index) {
  if (index === activeIndex) return;
  links[activeIndex]?.removeAttribute('aria-current');
  links[index].setAttribute('aria-current', 'location');
  activeIndex = index;
}

function position(section) {
  if (section === sections[0]) return 0;
  const offset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop);
  const maxScroll = document.documentElement.scrollHeight - innerHeight;
  return Math.max(0, Math.min(section.offsetTop - offset, maxScroll));
}

function navigate(index) {
  const section = sections[index];
  selected = index;
  activate(index);
  setMenu(false);
  section.tabIndex = -1;
  section.focus({preventScroll: true});
  clearHighlight();
  highlighted = section;
  restartAnimation(section, 'section-highlight');
  window.scrollTo({top: position(section), behavior: reducedMotion.matches ? 'auto' : 'smooth'});
}

// A single scroll position can represent several targets in a row or near the footer.
function highlight() {
  if (selected !== null) return;
  let index = 0;
  sections.forEach((section, i) => {
    if (i && section.offsetTop !== sections[i-1].offsetTop && position(section) <= scrollY + 2) {
      index = i;
    }
  });
  activate(index);
}

function releaseSelection() {
  selected = null;
  clearHighlight();
}
for (const event of ['wheel', 'touchmove', 'pointerdown']) {
  window.addEventListener(event, releaseSelection, {passive: true});
}
window.addEventListener('keydown', event => {
  if (event.defaultPrevented || event.target === slider || dialog.open) return;
  if (['ArrowDown','ArrowUp','PageDown','PageUp','Home','End',' '].includes(event.key)) {
    releaseSelection();
  }
});

history.scrollRestoration = 'manual';
function restoreSection() {
  const index = links.findIndex(link => link.hash === location.hash);
  navigate(Math.max(0, index));
}
for (const link of [...links, document.querySelector('.logo')]) {
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(null, '', link.hash);
    restoreSection();
  });
}
window.addEventListener('popstate', restoreSection);
window.addEventListener('scroll', highlight, {passive: true});
window.addEventListener('resize', () => {
  if (menu.offsetWidth === 0) setMenu(false);
  if (selected !== null) {
    window.scrollTo({top: position(sections[selected]), behavior: 'auto'});
  } else highlight();
});
if (location.hash) {
  restoreSection();
  document.fonts.ready.then(() => {
    if (selected !== null) window.scrollTo({top: position(sections[selected]), behavior: 'auto'});
  });
}
else highlight();
