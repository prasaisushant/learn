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
  chmod(box) {
    const who = ['Owner', 'Group', 'Others'];
    const what = [['read', 4, 'r'], ['write', 2, 'w'], ['execute', 1, 'x']];
    const boxes = who.map((w) => what.map(([name]) => el('input', { type: 'checkbox', ariaLabel: `${w} may ${name}` })));
    const table = el(
      'table',
      { className: 'viz-perms' },
      el('thead', {}, el('tr', {}, el('th', { textContent: 'Who' }), ...what.map(([name, value, letter]) => el('th', { textContent: `${letter} = ${value}`, title: name })))),
      el('tbody', {}, ...who.map((w, i) => el('tr', {}, el('th', { textContent: w, scope: 'row' }), ...boxes[i].map((b) => el('td', {}, el('label', {}, b)))))),
    );
    const [num, ln] = field('The number for chmod', '640', { inputMode: 'numeric', maxLength: 3 });
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const fromNumber = () => {
      if (!/^[0-7]{3}$/.test(num.value)) {
        out.textContent = 'Type three digits, each from 0 to 7.';
        return;
      }
      boxes.forEach((row, i) => row.forEach((b, k) => (b.checked = Boolean(Number(num.value[i]) & what[k][1]))));
      draw();
    };
    const draw = () => {
      const digits = boxes.map((row) => row.reduce((sum, b, k) => sum + (b.checked ? what[k][1] : 0), 0));
      num.value = digits.join('');
      const letters = boxes.map((row) => row.map((b, k) => (b.checked ? what[k][2] : '-')).join('')).join('');
      out.replaceChildren('ls -l shows ', el('code', { textContent: `-${letters}` }), '. The command is ', el('code', { textContent: `chmod ${num.value} FILE` }), '. ');
      const warn = digits[2] & 2 ? 'Careful: every user of the machine may change this file.' : digits[2] & 4 ? 'Every user of the machine may read this file.' : 'Users outside the group cannot read it.';
      out.append(el('strong', { textContent: warn }));
    };
    num.addEventListener('input', fromNumber);
    for (const b of boxes.flat()) b.addEventListener('change', draw);
    box.append(el('p', { textContent: 'Tick the boxes, or type a number. The other side follows.' }), table, el('div', { className: 'viz-fields' }, ln), out);
    fromNumber();
  },
  cron(box) {
    const [line, ll] = field('Minute, hour, day of month, month, day of week', '14 3 * * *');
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
    const months = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    const two = (x) => String(x).padStart(2, '0');
    const part = (text, min, max, unit, name) => {
      if (text === '*') return '';
      let m = text.match(/^\*\/(\d+)$/);
      if (m) {
        if (Number(m[1]) < 1 || Number(m[1]) > max) throw new Error();
        return `every ${m[1]} ${unit}s, counted from ${name(min)}`;
      }
      const list = text.split(',').map((p) => {
        m = p.match(/^(\d+)(?:-(\d+))?$/);
        const ends = m && [m[1], m[2] ?? m[1]].map(Number);
        if (!m || ends[0] < min || ends[1] > max || ends[0] > ends[1]) throw new Error();
        return m[2] ? `${name(ends[0])} to ${name(ends[1])}` : name(ends[0]);
      });
      return list.join(' and ');
    };
    const draw = () => {
      const f = line.value.trim().split(/\s+/);
      try {
        if (f.length !== 5) throw new Error();
        const plain = (x) => String(x);
        const [mi, h, d, mo, w] = [part(f[0], 0, 59, 'minute', plain), part(f[1], 0, 23, 'hour', (x) => `${x}:00`), part(f[2], 1, 31, 'day', (x) => `day ${x}`), part(f[3], 1, 12, 'month', (x) => months[x]), part(f[4], 0, 7, 'weekday', (x) => days[x])];
        const single = /^\d+$/;
        const time =
          single.test(f[0]) && single.test(f[1])
            ? `at ${two(f[1])}:${two(f[0])}`
            : `${mi ? (single.test(f[0]) ? `at minute ${mi}` : mi.startsWith('every') ? mi.replace(/, counted.*/, '') : `at the minutes ${mi}`) : 'every minute'}${h ? (h.startsWith('every') ? `, in every hour that fits "${f[1]}"` : `, in the hours ${h}`) : single.test(f[0]) ? ' of every hour' : ''}`;
        const day = d && w ? `${d}, and also on every ${w}` : d ? `on ${d}` : w ? `on ${w}` : 'every day';
        out.textContent = 'This job runs ';
        out.append(el('strong', { textContent: `${time}, ${day}${mo ? `, only in ${mo}` : ''}.` }));
        if (d && w) out.append(' (With both day fields set, one of them is enough.)');
      } catch {
        out.textContent = 'Type five fields with spaces between them: numbers, *, lists such as 1,15, ranges such as 1-5, or steps such as */10.';
      }
    };
    line.addEventListener('input', draw);
    const examples = ['*/10 * * * *', '0 9 * * 1-5', '30 2 1 * *', '0 0 13 * 5'].map((text) => {
      const b = el('button', { type: 'button', textContent: text });
      b.addEventListener('click', () => {
        line.value = text;
        draw();
      });
      return b;
    });
    box.append(el('div', { className: 'viz-fields' }, ll), el('div', { className: 'viz-choices' }, ...examples), out);
    draw();
  },
  load(box) {
    const inputs = [['1 minute', '9.20'], ['5 minutes', '6.10'], ['15 minutes', '2.40'], ['CPUs (nproc)', '4']].map(([l, v]) => field(l, v, { inputMode: 'decimal' }));
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const draw = () => {
      const [one, five, fifteen, cpus] = inputs.map(([i]) => Number(i.value));
      if ([one, five, fifteen].some((x) => !(x >= 0)) || !(cpus >= 1)) {
        out.textContent = 'Type three load numbers and at least 1 CPU.';
        return;
      }
      const per = one / cpus;
      out.textContent = `${one} ÷ ${cpus} CPUs = ${per.toFixed(2)} per CPU. `;
      out.append(
        el('strong', { textContent: per > 1 ? 'More work than the CPUs can do at once: something waits.' : per > 0.7 ? 'Busy, but still enough CPUs.' : 'No queue.' }),
        ` The trend: ${one > fifteen * 1.2 ? 'it is rising. The cause is probably still running.' : one < fifteen * 0.8 ? 'it is falling. The worst is over.' : 'it is stable.'}`,
        per > 1 ? ' Next question: does the work wait for the CPU, or for the disk?' : '',
      );
    };
    for (const [i] of inputs) i.addEventListener('input', draw);
    box.append(el('div', { className: 'viz-fields' }, ...inputs.map(([, l]) => l)), out);
    draw();
  },
  exit(box) {
    const [code, lc] = field('The number from echo $?', '137', { inputMode: 'numeric' });
    const out = el('p', { className: 'viz-out' });
    out.setAttribute('role', 'status');
    const names = { 1: 'SIGHUP', 2: 'SIGINT (Ctrl+C)', 3: 'SIGQUIT', 6: 'SIGABRT', 7: 'SIGBUS', 8: 'SIGFPE', 9: 'SIGKILL', 11: 'SIGSEGV', 13: 'SIGPIPE', 14: 'SIGALRM', 15: 'SIGTERM' };
    const known = {
      0: 'Success.',
      1: 'An error. The program decides what it means, so read its message. For grep, it only means "nothing found".',
      2: 'Often: wrong use of the command, such as an unknown option. The program decides.',
      126: 'The file was found, but could not be run. Often the x permission is missing.',
      127: 'Command not found. A typing mistake, not installed, or not in PATH.',
      255: 'Often used for "something went wrong", for example by ssh.',
    };
    const draw = () => {
      const x = Number(code.value);
      if (!/^\d{1,3}$/.test(code.value.trim()) || x > 255) out.textContent = 'Type a number from 0 to 255.';
      else if (known[x]) out.textContent = known[x];
      else if (x > 128 && x < 193) {
        out.textContent = `${x} − 128 = ${x - 128}. `;
        out.append(el('strong', { textContent: `Most likely ended by signal ${x - 128}${names[x - 128] ? `, ${names[x - 128]}` : ''}.` }), x === 137 ? ' Somebody used kill -9, or the kernel ran out of memory.' : '');
      } else out.textContent = 'No general meaning. The manual page of the program explains it.';
    };
    code.addEventListener('input', draw);
    box.append(el('div', { className: 'viz-fields' }, lc), out);
    draw();
  },
  pipeline(box) {
    const log = ['10:01 latte 4', '10:02 tea 3', '10:04 latte 4', '10:05 ERROR card', '10:07 cake 5', '10:08 latte 4', '10:09 ERROR card', '10:11 tea 3', '10:12 ERROR printer'];
    const drinks = (rows) => rows.map((r) => r.split(' ')[1]);
    const uniq = (rows) => {
      const groups = [];
      for (const r of rows) {
        if (groups.at(-1)?.[1] === r) groups.at(-1)[0] += 1;
        else groups.push([1, r]);
      }
      return groups.map(([k, r]) => `${String(k).padStart(7)} ${r}`);
    };
    const stages = [
      ['cat sales.log', () => log, 'All nine lines, as they are in the file.'],
      ['grep -v ERROR', (r) => r.filter((l) => !l.includes('ERROR')), '-v turns the search around: drop the lines with ERROR.'],
      ["awk '{print $2}'", drinks, 'Only the second word of each line.'],
      ['sort', (r) => [...r].sort(), 'Equal words now stand next to each other. uniq needs this.'],
      ['uniq -c', uniq, 'Equal neighbours become one line, with a count in front.'],
      ['sort -rn', (r) => [...r].sort((a, b) => parseInt(b) - parseInt(a) || (a < b ? 1 : -1)), 'By number (-n), the largest first (-r).'],
      ['head -n 1', (r) => r.slice(0, 1), 'Only the first line: the drink of the day.'],
    ];
    let now = 1;
    const pre = el('pre', { tabIndex: 0 });
    const say = el('p', { className: 'viz-out' });
    say.setAttribute('role', 'status');
    const less = el('button', { type: 'button', textContent: 'Take one away' });
    const more = el('button', { type: 'button', className: 'viz-main', textContent: 'Add the next command' });
    const draw = () => {
      let rows = [];
      for (const [, run] of stages.slice(0, now)) rows = run(rows);
      pre.replaceChildren(el('b', { textContent: `$ ${stages.slice(0, now).map(([c]) => c).join(' | ')}` }), `\n${rows.join('\n')}`);
      say.textContent = stages[now - 1][2];
      less.disabled = now === 1;
      more.disabled = now === stages.length;
    };
    less.addEventListener('click', () => {
      now -= 1;
      draw();
    });
    more.addEventListener('click', () => {
      now += 1;
      draw();
    });
    box.append(el('p', { textContent: 'The question: what did the café sell most often? Add one command after the other, and watch the lines change.' }), pre, say, el('div', { className: 'viz-controls' }, less, more));
    draw();
  },
};
for (const box of document.querySelectorAll('.viz-try')) tools[box.dataset.try](box);
