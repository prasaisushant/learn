// Stories with a Next button, guesses, small tools and the ticks for finished
// pages. Ticks are kept in this browser only and are never sent anywhere.

const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

/* ---------- picture stories ---------- */

for (const figure of document.querySelectorAll('.viz-story')) {
  const steps = [...figure.querySelectorAll('.viz-step')];
  const captions = [...figure.querySelectorAll('.viz-captions li')];
  const back = el('button', { type: 'button', textContent: 'Back' });
  const next = el('button', { type: 'button', className: 'viz-main' });
  const count = el('span', { className: 'viz-steps' });
  let now = 0;
  const show = (i) => {
    now = i;
    steps.forEach((s, k) => s.classList.toggle('is-on', k === i));
    captions.forEach((c, k) => c.classList.toggle('is-on', k === i));
    const hi = steps[i].dataset.hi.split(' ');
    for (const node of figure.querySelectorAll('.viz-node')) node.classList.toggle('is-hi', hi.includes(node.dataset.node));
    back.disabled = i === 0;
    next.textContent = i === steps.length - 1 ? 'Again from the start' : 'Next step';
    count.textContent = `${i + 1} of ${steps.length}`;
  };
  back.addEventListener('click', () => show(now - 1));
  next.addEventListener('click', () => show((now + 1) % steps.length));
  figure.querySelector('.viz-captions').setAttribute('aria-live', 'polite');
  figure.append(el('div', { className: 'viz-controls' }, back, next, count));
  figure.classList.add('is-live');
  show(0);
}

/* ---------- guesses ---------- */

for (const guess of document.querySelectorAll('.viz-guess')) {
  const buttons = [...guess.querySelectorAll('.viz-choices button')];
  const details = guess.querySelector('details');
  if (!buttons.length) continue;
  const reveal = (chosen) => {
    for (const b of buttons) {
      b.disabled = true;
      if (b.dataset.right === '1') b.classList.add('is-right');
      else if (b === chosen) b.classList.add('is-wrong');
    }
    details.open = true;
  };
  for (const b of buttons) b.addEventListener('click', () => reveal(b));
  details.addEventListener('toggle', () => details.open && reveal(null));
}

/* ---------- finished pages ---------- */

const KEY = 'finished-pages';
const path = (href) => new URL(href, location.href).pathname.replace(/\/?$/, '/');
const read = () => {
  try {
    return new Set(JSON.parse(localStorage.getItem(KEY)) ?? []);
  } catch {
    return new Set();
  }
};
const write = (set) => {
  try {
    localStorage.setItem(KEY, JSON.stringify([...set]));
  } catch {
    // Storage can be switched off. Then the ticks last until the page closes.
  }
};

for (const button of document.querySelectorAll('.viz-done')) {
  const here = path(location.href);
  const paint = () => {
    const done = read().has(here);
    button.textContent = done ? '✓ Done' : 'Mark this page as done';
    button.setAttribute('aria-pressed', String(done));
  };
  button.hidden = false;
  button.addEventListener('click', () => {
    const set = read();
    if (!set.delete(here)) set.add(here);
    write(set);
    paint();
  });
  paint();
}

for (const route of document.querySelectorAll('.viz-route')) {
  const done = read();
  const links = [...route.querySelectorAll('details:not([data-extra]) li a')];
  const isDone = (a) => done.has(path(a.href));
  for (const a of links) a.classList.toggle('is-done', isDone(a));
  const open = links.find((a) => !isDone(a));
  const total = links.filter(isDone).length;
  if (total) {
    const state = route.querySelector('.viz-route-state');
    state.hidden = false;
    state.append(
      el('progress', { max: links.length, value: total }),
      el('span', { textContent: `${total} of ${links.length} pages done.` }),
    );
    if (open) state.append(el('a', { href: open.href, textContent: `Go on with: ${open.querySelector('strong').textContent}` }));
  }
  for (const stage of route.querySelectorAll('details')) {
    const pages = [...stage.querySelectorAll('li a')];
    const ready = pages.filter(isDone).length;
    if (ready) stage.querySelector('.viz-count').textContent = `${ready} of ${pages.length} done`;
    if (total) stage.open = pages.includes(open);
  }
}

/* ---------- small tools ---------- */

const field = (label, value, props = {}) => {
  const input = el('input', { type: 'text', value, autocomplete: 'off', spellcheck: false, ...props });
  return [input, el('label', {}, label, input)];
};
const toNumber = (text) => {
  const parts = text.trim().split('.');
  if (parts.length !== 4 || parts.some((p) => !/^\d{1,3}$/.test(p) || Number(p) > 255)) return null;
  return parts.reduce((sum, p) => sum * 256 + Number(p), 0);
};
const toText = (num) => [24, 16, 8, 0].map((s) => Math.floor(num / 2 ** s) % 256).join('.');
const network = (num, prefix) => num - (num % 2 ** (32 - prefix));

const tools = {
  binary(box) {
    const out = el('p', { className: 'viz-out' });
    const bits = [128, 64, 32, 16, 8, 4, 2, 1].map((value) => {
      const b = el('button', { type: 'button', className: 'viz-bit' });
      b.setAttribute('aria-pressed', 'false');
      b.setAttribute('aria-label', `Switch for ${value}`);
      b.append(el('small', { textContent: value }), el('b', { textContent: '0' }));
      b.addEventListener('click', () => {
        const on = b.getAttribute('aria-pressed') !== 'true';
        b.setAttribute('aria-pressed', String(on));
        b.querySelector('b').textContent = on ? '1' : '0';
        draw();
      });
      return b;
    });
    let task = 5;
    const draw = () => {
      const on = bits.filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => Number(b.querySelector('small').textContent));
      const sum = on.reduce((a, b) => a + b, 0);
      out.textContent = `${on.length > 1 ? `${on.join(' + ')} = ` : ''}${sum}. `;
      if (sum === task) {
        task = 1 + Math.floor(Math.random() * 254);
        if (task === sum) task += 1;
        out.append(el('strong', { textContent: `Yes! Now make ${task}.` }));
      } else out.append(`Task: make ${task}.`);
    };
    box.append(el('p', { textContent: 'Each switch adds its number when it is on. Press them.' }), el('div', { className: 'viz-bits' }, ...bits), out);
    draw();
  },
  street(box) {
    const [a, la] = field('My address', '192.168.1.11');
    const [m, lm] = field('My street size (24 = first three numbers)', '24', { inputMode: 'numeric' });
    const [b, lb] = field('Where the letter goes', '192.168.1.200');
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const draw = () => {
      const [x, y, p] = [toNumber(a.value), toNumber(b.value), Number(m.value)];
      if (x === null || y === null || !/^\d+$/.test(m.value.trim()) || p < 1 || p > 32) {
        out.textContent = 'Type two addresses with four numbers from 0 to 255, and a size from 1 to 32.';
        return;
      }
      const same = network(x, p) === network(y, p);
      out.textContent = `My street is ${toText(network(x, p))}/${p}. The letter goes to ${toText(network(y, p))}/${p}. `;
      out.append(el('strong', { textContent: same ? 'Same street: directly to the door.' : 'Another street: to the router.' }));
    };
    for (const i of [a, m, b]) i.addEventListener('input', draw);
    box.append(el('div', { className: 'viz-fields' }, la, lm, lb), out);
    draw();
  },
  download(box) {
    const [size, ls] = field('File in megabytes (MB)', '1000', { inputMode: 'decimal' });
    const [speed, lp] = field('Line in megabits per second (Mbit/s)', '100', { inputMode: 'decimal' });
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const draw = () => {
      const [s, p] = [Number(size.value), Number(speed.value)];
      if (!(s > 0) || !(p > 0)) {
        out.textContent = 'Type two numbers larger than 0.';
        return;
      }
      const t = (s * 8) / p;
      const time = t < 120 ? `${Number(t.toFixed(1))} seconds` : t < 7200 ? `${Number((t / 60).toFixed(1))} minutes` : `${Number((t / 3600).toFixed(1))} hours`;
      out.textContent = `${s} MB × 8 = ${s * 8} megabits. ${s * 8} ÷ ${p} = `;
      out.append(el('strong', { textContent: `about ${time}` }), ', at best.');
    };
    for (const i of [size, speed]) i.addEventListener('input', draw);
    box.append(el('div', { className: 'viz-fields' }, ls, lp), out);
    draw();
  },
  subnet(box) {
    const [a, la] = field('Address', '192.168.1.130');
    const range = el('input', { type: 'range', min: 8, max: 30, value: 26 });
    const label = el('label', {}, 'Prefix', range);
    const out = el('dl', { className: 'viz-facts' });
    const draw = () => {
      const x = toNumber(a.value);
      const p = Number(range.value);
      range.setAttribute('aria-valuetext', `/${p}`);
      if (x === null) {
        out.replaceChildren(el('dt', { textContent: 'Type four numbers from 0 to 255 with dots between them.' }));
        return;
      }
      const size = 2 ** (32 - p);
      const net = network(x, p);
      const rows = {
        Prefix: `/${p}`,
        Mask: toText(2 ** 32 - size),
        Network: toText(net),
        'First host': toText(net + 1),
        'Last host': toText(net + size - 2),
        Broadcast: toText(net + size - 1),
        Hosts: String(size - 2),
      };
      out.replaceChildren(...Object.entries(rows).map(([k, v]) => el('div', {}, el('dt', { textContent: k }), el('dd', { textContent: v }))));
    };
    for (const i of [a, range]) i.addEventListener('input', draw);
    box.append(el('p', { textContent: 'Move the slider and watch how the network grows and shrinks.' }), el('div', { className: 'viz-fields' }, la, label), out);
    draw();
  },
};
for (const box of document.querySelectorAll('.viz-try')) tools[box.dataset.try](box);
