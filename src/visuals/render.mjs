// Turns small text blocks in Markdown into pictures and cards. See README.md.
import { icons } from './icons.mjs';
import { renderAlgo } from './algo.mjs';

const COLORS = ['blue', 'green', 'orange', 'red', 'purple', 'gray'];
const W = 520;
const esc = (s) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const inline = (s) =>
  esc(s)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>');
const plain = (s) => s.replace(/[`*]/g, '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1');
const lines = (source) => source.split('\n').map((l) => l.trim()).filter(Boolean);
const bad = (kind, line) => {
  throw new Error(`Bad line in ${kind} block: ${line}`);
};
const cells = (line) => line.split('|').map((s) => s.trim());
const n = (x) => Math.round(x * 10) / 10;

const icon = (name) => {
  if (!icons[name]) throw new Error(`Unknown icon: ${name}`);
  return `<svg class="viz-icon viz-${icons[name][0]}" viewBox="0 0 48 48" aria-hidden="true">${icons[name][1]}</svg>`;
};

/* ---------- scene ---------- */

const textWidth = (s, size) => s.length * size * 0.56;

// Keep a centred text inside the picture.
const fit = (x, text, size) => {
  const half = textWidth(text, size) / 2 + 4;
  return n(half * 2 > W ? W / 2 : Math.min(Math.max(x, half), W - half));
};

function pill(x, y, text, color) {
  const w = textWidth(text, 12.5) + 18;
  const cx = Math.min(Math.max(x, w / 2 + 2), W - w / 2 - 2);
  return (
    `<rect class="viz-pill" x="${n(cx - w / 2)}" y="${n(y - 11)}" width="${n(w)}" height="22" rx="11"/>` +
    `<text class="viz-pill-text" x="${n(cx)}" y="${n(y + 4.5)}">${esc(text)}</text>`
  );
}

// The point where the line from node a to b leaves the space of a.
function edge(a, b) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const hw = 32;
  const hh = dy > 0 ? a.below : 30;
  const f = Math.min(dx ? hw / Math.abs(dx) : 9, dy ? hh / Math.abs(dy) : 9, 0.45);
  return [a.x + dx * f, a.y + dy * f];
}

function packet(path, text, color, nodes, live) {
  const ids = path.split('>').map((id) => {
    if (!nodes[id]) throw new Error(`Unknown node in scene: ${id}`);
    return nodes[id];
  });
  let out = '';
  let at = null;
  ids.slice(1).forEach((b, i) => {
    const a = ids[i];
    let [x1, y1] = edge(a, b);
    let [x2, y2] = edge(b, a);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    // Keep to one side, so that question and answer do not lie on each other.
    const ox = (-(y2 - y1) / len) * -9;
    const oy = ((x2 - x1) / len) * -9;
    [x1, x2, y1, y2] = [x1 + ox, x2 + ox, y1 + oy, y2 + oy];
    out += `<path class="viz-arrow" d="M${n(x1)} ${n(y1)}L${n(x2)} ${n(y2)}" marker-end="url(#viz-head-${color})"/>`;
    if (live)
      out += `<circle class="viz-dot" cx="${n(x1)}" cy="${n(y1)}" r="4.5" style="--dx:${n(x2 - x1)}px;--dy:${n(y2 - y1)}px;--wait:${i * 0.5}s"/>`;
    if (i === Math.floor((ids.length - 2) / 2)) {
      at = [(x1 + x2) / 2 + ox * 0.6, (y1 + y2) / 2 + oy * 0.6];
      // A long text on a short line goes above the devices, not over them.
      if (Math.abs(y2 - y1) < 30 && Math.abs(x2 - x1) < textWidth(text, 12.5) + 10) at[1] = Math.min(a.y, b.y) - 38;
    }
  });
  if (text) out += pill(at[0], at[1], text, color);
  return `<g class="viz-${color}">${out}</g>`;
}

export function renderScene(source) {
  const nodes = {};
  const links = [];
  const groups = [];
  const notes = [];
  const packets = [];
  const steps = [];
  let title = '';
  let m;
  for (const line of lines(source)) {
    if ((m = line.match(/^title (.+)$/))) title = m[1];
    else if ((m = line.match(/^group "([^"]*)" ([\w,]+)(?: (\w+))?$/))) groups.push({ label: m[1], ids: m[2].split(','), color: m[3] ?? 'gray' });
    else if ((m = line.match(/^note ([\d.]+),([\d.]+) "([^"]+)"(?: (\w+))?$/))) notes.push({ x: 40 + m[1] * 4.4, y: 40 + m[2] * 110, text: m[3], color: m[4] ?? 'gray' });
    else if ((m = line.match(/^step (.+)$/))) {
      const [caption, moves = '', hi = ''] = cells(m[1]);
      steps.push({
        caption,
        moves: moves.split(';').map((s) => s.trim()).filter(Boolean).map((s) => {
          const p = s.match(/^(\w+(?:>\w+)+)(?: "([^"]*)")?(?: (\w+))?$/);
          if (!p) bad('scene', line);
          return { path: p[1], text: p[2] ?? '', color: p[3] ?? 'blue' };
        }),
        hi: hi.replace(/^hi\s*/, '').split(',').map((s) => s.trim()).filter(Boolean),
      });
    } else if ((m = line.match(/^(\w+) (--|\.\.|==|-x) (\w+)(?: "([^"]*)")?$/))) links.push({ a: m[1], kind: m[2], b: m[3], label: m[4] ?? '' });
    else if ((m = line.match(/^(\w+(?:>\w+)+)(?: "([^"]*)")?(?: (\w+))?$/))) packets.push({ path: m[1], text: m[2] ?? '', color: m[3] ?? 'blue' });
    else if ((m = line.match(/^(\w+) (\w+) ([\d.]+),([\d.]+)(?: "([^"]*)")?(?: "([^"]*)")?(?: (\w+))?$/)) && icons[m[2]])
      nodes[m[1]] = { icon: m[2], x: 40 + m[3] * 4.4, y: 40 + m[4] * 110, label: m[5] ?? '', sub: m[6] ?? '', color: m[7] ?? icons[m[2]][0], below: m[6] ? 62 : m[5] ? 48 : 30 };
    else bad('scene', line);
  }
  if (!title) throw new Error('A scene needs a title');
  const get = (id) => nodes[id] ?? bad('scene', `unknown node ${id}`);
  const all = Object.values(nodes);
  const top = Math.min(...all.map((d) => d.y - (steps.length || packets.length ? 52 : 34)), ...notes.map((d) => d.y - 16), ...groups.flatMap((g) => g.ids.map((i) => get(i).y - 56)));
  const bottom = Math.max(...all.map((d) => d.y + d.below + 6), ...notes.map((d) => d.y + 10), ...groups.flatMap((g) => g.ids.map((i) => get(i).y + get(i).below + 12)));

  let svg = '';
  for (const g of groups) {
    const ns = g.ids.map(get);
    const half = (d) => Math.max(36, textWidth(d.label, 13) / 2 + 6, textWidth(d.sub, 11.5) / 2 + 6);
    const x1 = Math.max(2, Math.min(...ns.map((d) => d.x - half(d))));
    const x2 = Math.min(W - 2, Math.max(...ns.map((d) => d.x + half(d)), x1 + textWidth(g.label, 12) + 20));
    const y1 = Math.min(...ns.map((d) => d.y)) - 52;
    const y2 = Math.max(...ns.map((d) => d.y + d.below)) + 8;
    svg += `<g class="viz-${g.color}"><rect class="viz-group" x="${n(x1)}" y="${n(y1)}" width="${n(x2 - x1)}" height="${n(y2 - y1)}" rx="12"/><text class="viz-group-text" x="${n(x1 + 10)}" y="${n(y1 + 16)}">${esc(g.label)}</text></g>`;
  }
  for (const l of links) {
    const a = get(l.a);
    const b = get(l.b);
    const [x1, y1] = edge(a, b);
    const [x2, y2] = edge(b, a);
    const kind = { '--': 'line', '..': 'radio', '==': 'thick', '-x': 'cut' }[l.kind];
    svg += `<path class="viz-link viz-link-${kind}" d="M${n(x1)} ${n(y1)}L${n(x2)} ${n(y2)}"/>`;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    if (kind === 'cut') svg += `<path class="viz-cross" d="M${n(mx - 8)} ${n(my - 8)}l16 16M${n(mx + 8)} ${n(my - 8)}l-16 16"/>`;
    if (l.label) {
      const flat = Math.abs(y2 - y1) < Math.abs(x2 - x1) * 0.5;
      svg += `<text class="viz-small" x="${n(flat ? mx : mx + 8)}" y="${n(flat ? my + (kind === 'cut' ? 24 : packets.length || steps.length ? 34 : 17) : my + 4)}"${flat ? '' : ' style="text-anchor:start"'}>${esc(l.label)}</text>`;
    }
  }
  for (const [id, d] of Object.entries(nodes)) {
    svg +=
      `<g class="viz-node viz-${d.color}" data-node="${id}"><circle class="viz-halo" cx="${n(d.x)}" cy="${n(d.y)}" r="29"/>` +
      `<g transform="translate(${n(d.x - 24)} ${n(d.y - 24)})">${icons[d.icon][1]}</g>` +
      (d.label ? `<text class="viz-label" x="${fit(d.x, d.label, 15.5)}" y="${n(d.y + 41)}">${esc(d.label)}</text>` : '') +
      (d.sub ? `<text class="viz-small" x="${fit(d.x, d.sub, 13.5)}" y="${n(d.y + 55)}">${esc(d.sub)}</text>` : '') +
      '</g>';
  }
  for (const p of packets) svg += packet(p.path, p.text, p.color, nodes, false);
  for (const t of notes) {
    svg += `<g class="viz-${t.color}"><text class="viz-note" x="${n(t.x)}" y="${n(t.y)}">${esc(t.text)}</text></g>`;
  }
  steps.forEach((s, i) => {
    s.hi.forEach(get);
    svg += `<g class="viz-step" data-step="${i}" data-hi="${s.hi.join(' ')}">${s.moves.map((p) => packet(p.path, p.text, p.color, nodes, true)).join('')}</g>`;
  });
  const heads = COLORS.map((c) => `<marker id="viz-head-${c}" class="viz-${c}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="viz-head" d="M0 0L10 5L0 10z"/></marker>`).join('');
  const captions = steps.length ? `<ol class="viz-captions">${steps.map((s) => `<li>${inline(s.caption)}</li>`).join('')}</ol>` : '';
  return (
    `<figure class="viz not-content${steps.length ? ' viz-story' : ''}">` +
    `<svg class="viz-scene" viewBox="0 ${n(top)} ${W} ${n(bottom - top)}" role="img" aria-label="${esc(plain(title))}"><defs>${heads}</defs>${svg}</svg>` +
    `<figcaption>${inline(title)}</figcaption>${captions}</figure>`
  );
}

/* ---------- other pictures ---------- */

function renderCards(source) {
  const items = lines(source).map((line) => {
    const [name, title, text] = cells(line);
    if (!title) bad('cards', line);
    return `<li class="viz-${icons[name]?.[0]}">${icon(name)}<div><strong>${inline(title)}</strong>${text ? `<p>${inline(text)}</p>` : ''}</div></li>`;
  });
  return `<ul class="viz-cards not-content" data-count="${items.length % 3 === 0 ? 3 : 2}">${items.join('')}</ul>`;
}

// row Name / seg text | caption | color | width
function renderBoxes(source) {
  let title = '';
  const rows = [];
  for (const line of lines(source)) {
    if (line.startsWith('title ')) title = line.slice(6);
    else if (line === 'row' || line.startsWith('row ')) rows.push({ name: line.slice(4), segs: [] });
    else if (line.startsWith('seg ') && rows.length) {
      const [text, caption = '', color = 'gray', width = '1'] = cells(line.slice(4));
      if (!COLORS.includes(color) || !(Number(width) > 0)) bad('boxes', line);
      rows.at(-1).segs.push(`<li class="viz-${color}" style="--w:${Number(width)}"><b>${inline(text)}</b>${caption ? `<small>${inline(caption)}</small>` : ''}</li>`);
    } else bad('boxes', line);
  }
  if (!title) throw new Error('A boxes block needs a title');
  return (
    `<figure class="viz not-content"><div class="viz-rows">` +
    rows.map((r) => `<div class="viz-row">${r.name ? `<span>${inline(r.name)}</span>` : ''}<ul>${r.segs.join('')}</ul></div>`).join('') +
    `</div><figcaption>${inline(title)}</figcaption></figure>`
  );
}

// Label | percent of the full width | value | color
function renderBars(source) {
  let title = '';
  const rows = [];
  for (const line of lines(source)) {
    if (line.startsWith('title ')) {
      title = line.slice(6);
      continue;
    }
    const [label, part, value, color = 'blue'] = cells(line);
    if (!value || !(Number(part) >= 0 && Number(part) <= 100) || !COLORS.includes(color)) bad('bars', line);
    rows.push(`<li class="viz-${color}"><span>${inline(label)}</span><i style="--w:${Number(part)}%"></i><b>${inline(value)}</b></li>`);
  }
  if (!title) throw new Error('A bars block needs a title');
  return `<figure class="viz not-content"><ul class="viz-bars">${rows.join('')}</ul><figcaption>${inline(title)}</figcaption></figure>`;
}

// icon label | text   (two spaces more: one level deeper)
function renderTree(source) {
  let title = '';
  const root = { items: [] };
  const open = [{ depth: -1, node: root }];
  for (const line of source.split('\n').filter((l) => l.trim())) {
    if (line.startsWith('title ')) {
      title = line.slice(6);
      continue;
    }
    const depth = line.search(/\S/) / 2;
    const [head, text = ''] = cells(line);
    const [, name, label] = head.match(/^(\w+) (.+)$/) ?? [];
    if (!icons[name] || !Number.isInteger(depth)) bad('tree', line);
    while (open.at(-1).depth >= depth) open.pop();
    const node = { name, label, text, items: [] };
    open.at(-1).node.items.push(node);
    open.push({ depth, node });
  }
  if (!title) throw new Error('A tree needs a title');
  const list = (items) =>
    `<ul>${items.map((d) => `<li><div>${icon(d.name)}<span><b>${inline(d.label)}</b>${d.text ? ` <small>${inline(d.text)}</small>` : ''}</span></div>${d.items.length ? list(d.items) : ''}</li>`).join('')}</ul>`;
  return `<figure class="viz not-content"><div class="viz-tree">${list(root.items)}</div><figcaption>${inline(title)}</figcaption></figure>`;
}

/* ---------- cards that make the reader think ---------- */

function renderGuess(source) {
  let question = '';
  const choices = [];
  let answer = '';
  for (const line of lines(source)) {
    const text = line.slice(2).trim();
    if (line.startsWith('? ')) question = text;
    else if (line.startsWith('- ') || line.startsWith('+ ')) choices.push({ text, right: line[0] === '+' });
    else if (line.startsWith('! ')) answer += (answer ? ' ' : '') + text;
    else bad('guess', line);
  }
  if (!question || !answer || (choices.length && choices.filter((c) => c.right).length !== 1)) bad('guess', source);
  return (
    `<div class="viz-card viz-guess viz-purple not-content">${icon('question')}<div><p class="viz-kicker">Guess first</p><p class="viz-title">${inline(question)}</p>` +
    (choices.length ? `<div class="viz-choices">${choices.map((c) => `<button type="button" data-right="${c.right ? 1 : 0}">${inline(c.text)}</button>`).join('')}</div>` : '') +
    `<details><summary>Show the answer</summary><p>${choices.length ? `<strong>${inline(choices.find((c) => c.right).text)}.</strong> ` : ''}${inline(answer)}</p></details></div></div>`
  );
}

const card = (name, color, kicker) => (source) => {
  const [title, ...rest] = lines(source);
  return (
    `<div class="viz-card viz-${color} not-content">${icon(name)}<div><p class="viz-kicker">${kicker}</p><p class="viz-title">${inline(title)}</p>` +
    rest.map((p) => `<p>${inline(p)}</p>`).join('') + '</div></div>'
  );
};

// The end of a page: what is new, and a reason to go on.
// line 1: what the reader can do now. line 2: the open question. line 3: link | title
function renderNext(source) {
  const [win, hook, link = ''] = lines(source);
  const [href, title] = cells(link);
  if (!title) bad('next', source);
  return (
    `<div class="viz-next not-content"><div class="viz-win viz-green">${icon('yes')}<p><strong>You can do this now:</strong> ${inline(win)}</p>` +
    `<button type="button" class="viz-done" hidden>Mark this page as done</button></div>` +
    `<a class="viz-hook" href="${esc(href)}"><span>${inline(hook)}</span><strong>Next: ${inline(title)}</strong></a></div>`
  );
}

// stage icon | name | what happens | extra (optional: its pages have no ticks)
// page address | title | question
function renderRoute(source) {
  const stages = [];
  for (const line of lines(source)) {
    if (line.startsWith('stage ')) stages.push({ head: cells(line.slice(6)), pages: [] });
    else if (line.startsWith('page ') && stages.length) stages.at(-1).pages.push(cells(line.slice(5)));
    else bad('route', line);
  }
  return (
    `<div class="viz-route not-content"><p class="viz-route-state" hidden></p>` +
    stages
      .map(
        ({ head: [name, title, text, extra], pages }, i) =>
          `<details${i === 0 ? ' open' : ''}${extra ? ' data-extra' : ''}><summary>${icon(name)}<span><strong>${inline(title)}</strong><small>${inline(text)}</small></span><em class="viz-count">${pages.length} ${pages.length === 1 ? 'page' : 'pages'}</em></summary>` +
          `<ol>${pages.map(([href, label, q]) => `<li><a href="${esc(href)}"><strong>${inline(label)}</strong><small>${inline(q)}</small></a></li>`).join('')}</ol></details>`,
      )
      .join('') +
    '</div>'
  );
}

const TRY = {
  binary: 'Eight switches',
  street: 'Same street or not?',
  download: 'How long does it take?',
  subnet: 'Subnet calculator',
  chmod: 'Permissions: letters and numbers',
  cron: 'Read a line of cron',
  load: 'Is the load too high?',
  exit: 'What does this exit code say?',
  pipeline: 'Build a pipe, step by step',
};
function renderTry(source) {
  const name = source.trim();
  if (!TRY[name]) bad('try', source);
  return `<div class="viz-try not-content" data-try="${name}"><p class="viz-kicker">Try it</p><p class="viz-title">${TRY[name]}</p><noscript><p>This small tool needs JavaScript.</p></noscript></div>`;
}

export const blocks = {
  scene: renderScene,
  algo: renderAlgo,
  cards: renderCards,
  boxes: renderBoxes,
  bars: renderBars,
  tree: renderTree,
  guess: renderGuess,
  story: card('cafe', 'orange', 'The Blue Cup'),
  fact: card('star', 'orange', 'Surprising, but true'),
  next: renderNext,
  route: renderRoute,
  try: renderTry,
};
