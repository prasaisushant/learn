// The `algo` block: a data structure that changes step by step. See README.md.
const COLORS = ['blue', 'green', 'orange', 'red', 'purple', 'gray'];
const W = 520;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const inline = (s) =>
  esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
const n = (x) => Math.round(x * 10) / 10;
const words = (s) => s.trim().split(/\s+/).filter(Boolean);
const show = (s) => (s === '_' ? '' : s.replace(/(?<=.)_(?=.)/g, ' '));
const bad = (line, why = '') => {
  throw new Error(`Bad line in algo block: ${line}${why && ` (${why})`}`);
};

const text = (x, y, s, size = 14, extra = '') =>
  `<text x="${n(x)}" y="${n(y)}" style="font-size:${size}px${extra}">${esc(s)}</text>`;
const shrink = (s, room, size) => n(Math.max(8, Math.min(size, room / (Math.max(1, s.length) * 0.6))));
const cell = (x, y, w, h, s, color) =>
  `<g class="viz-${color ?? 'gray'}"><rect ${color ? 'class="viz-tint"' : 'fill="none"'} x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" rx="3" style="stroke:var(--c);stroke-width:${color ? 2 : 1}"/>` +
  `${text(x + w / 2, y + h / 2 + 5, show(s), shrink(show(s), w - 6, 15), color ? ';font-weight:700' : '')}</g>`;

/* Level order, as in LeetCode: the children of a missing node are left out. */
function readTree(list, line) {
  const nodes = [];
  const at = {};
  const make = (value, depth, slot, parent) => {
    const node = { value, depth, slot, parent, i: nodes.length };
    nodes.push(node);
    at[`#${node.i}`] = node;
    at[value] ??= node;
    return node;
  };
  if (!list.length || list[0] === '-') return { nodes, at };
  const queue = [make(list[0], 0, 0, null)];
  let k = 1;
  while (k < list.length) {
    const parent = queue.shift();
    if (!parent) bad(line, 'a value without a parent');
    for (const side of [0, 1]) {
      const value = list[k++];
      if (value !== undefined && value !== '-') queue.push(make(value, parent.depth + 1, parent.slot * 2 + side, parent));
    }
  }
  return { nodes, at };
}

// "blue 0,2-4; green 5" gives a map from cell to colour.
function readMarks(source, line, expand) {
  const marks = {};
  for (const part of source.split(';').map((s) => s.trim()).filter(Boolean)) {
    const [color, ids, ...rest] = words(part);
    if (!COLORS.includes(color) || !ids || rest.length) bad(line, `mark ${part}`);
    for (const id of ids.split(',')) for (const k of expand(id)) marks[k] = color;
  }
  return marks;
}

export function renderAlgo(source) {
  let title = '';
  let kind = '';
  const start = { array: [], tree: null, grid: [], cols: [], names: [], rows: [], labels: {}, links: [], places: {}, note: '' };
  const steps = [];
  const setKind = (k, line) => {
    if (kind && kind !== k) bad(line, `the block already shows a ${kind}`);
    kind = k;
  };
  const readLink = (s, line) => {
    const m = s.trim().match(/^(\S+?)(>|\s+)(\S+)(?:\s+"([^"]*)")?$/);
    if (!m) bad(line, 'link');
    return { a: m[1], b: m[3], arrow: m[2] === '>', label: m[4] ?? '' };
  };
  const readGrid = (s) => s.split(' / ').map(words);

  for (const line of source.split('\n').map((l) => l.trim()).filter(Boolean)) {
    const [, key, rest = ''] = line.match(/^(\w+)(?:\s+(.*))?$/) ?? bad(line);
    if (key === 'title') title = rest;
    else if (key === 'array') { setKind('array', line); start.array = words(rest); }
    else if (key === 'tree') { setKind('tree', line); start.tree = readTree(words(rest), line); }
    else if (key === 'grid') { setKind('grid', line); start.grid = readGrid(rest); }
    else if (key === 'cols') start.cols = words(rest);
    else if (key === 'names') start.names = words(rest);
    else if (key === 'node') {
      setKind('graph', line);
      const m = rest.match(/^(\S+) ([\d.]+),([\d.]+)(?: "([^"]*)")?$/) ?? bad(line);
      start.places[m[1]] = { x: 26 + m[2] * 4.68, y: 26 + m[3] * 84, text: m[4] ?? m[1] };
    } else if (key === 'link') { setKind('graph', line); start.links.push(readLink(rest, line)); }
    else if (key === 'row') start.rows.push(rest);
    else if (key === 'step') steps.push([line, rest]);
    else bad(line, `unknown word ${key}`);
  }
  if (!title || !kind || !steps.length) throw new Error('An algo block needs a title, a picture and at least one step');

  const setRow = (rows, s, line) => {
    const m = s.match(/^([^:]+):(.*)$/) ?? bad(line, 'row name: values');
    const i = rows.findIndex((r) => r.name === m[1].trim());
    const row = { name: m[1].trim(), values: words(m[2]) };
    if (i < 0) rows.push(row);
    else rows[i] = row;
  };
  let state = { ...start, rows: [] };
  for (const r of start.rows) setRow(state.rows, r, r);

  const frames = steps.map(([line, rest]) => {
    const [caption, ...fields] = rest.split(' | ').map((s) => s.trim());
    state = { ...state, rows: [...state.rows], labels: { ...state.labels }, links: [...state.links], grid: state.grid.map((r) => [...r]), at: {}, marks: {}, edges: {}, note: '' };
    const has = (id) => {
      const ok = kind === 'array' ? /^\d+$/.test(id) && id < state.array.length
        : kind === 'tree' ? state.tree.at[id]
        : kind === 'graph' ? state.places[id]
        : state.grid[id.split(':')[0]]?.[id.split(':')[1]] !== undefined;
      if (!ok) bad(line, `there is no ${id}`);
      return id;
    };
    const expand = (id) => {
      if (kind === 'array' && /^\d+-\d+$/.test(id)) {
        const [a, b] = id.split('-').map(Number);
        return Array.from({ length: Math.max(0, b - a + 1) }, (_, k) => has(String(a + k)));
      }
      const m = kind === 'grid' && id.match(/^(\d+):(\d+)-(\d+):(\d+)$/);
      if (m) {
        const out = [];
        for (let r = +m[1]; r <= +m[3]; r++) for (let c = +m[2]; c <= +m[4]; c++) out.push(has(`${r}:${c}`));
        return out;
      }
      return [has(id)];
    };
    let marks = '';
    for (const f of fields) {
      const [, key, value = ''] = f.match(/^(\w+)(?:\s+(.*))?$/) ?? bad(line, f);
      if (key === 'at') for (const p of words(value)) { const [k, v] = p.split('='); v !== undefined ? state.at[k] = Number(v) : bad(line, p); }
      else if (key === 'mark') marks = value;
      else if (key === 'array') state.array = words(value);
      else if (key === 'tree') state.tree = readTree(words(value), line);
      else if (key === 'grid') state.grid = readGrid(value);
      else if (key === 'row') setRow(state.rows, value, line);
      else if (key === 'note') state.note = value;
      else if (key === 'set') for (const p of words(value)) {
        const [k, v] = p.split('=');
        if (v === undefined) bad(line, p);
        has(k);
        if (kind === 'array') state.array = state.array.with(Number(k), v);
        else if (kind === 'grid') state.grid[k.split(':')[0]][k.split(':')[1]] = v;
        else bad(line, 'set works for arrays and grids');
      } else if (key === 'label') for (const p of words(value)) { const [k, v] = p.split('='); state.labels[has(k)] = v ?? ''; }
      else if (key === 'link') for (const s of value.split(';')) state.links.push(readLink(s, line));
      else if (key === 'cut') for (const s of value.split(';')) {
        const c = readLink(s, line);
        const i = state.links.findIndex((l) => l.a === c.a && l.b === c.b);
        if (i < 0) bad(line, `no link ${s}`);
        state.links.splice(i, 1);
      } else if (key === 'edge') for (const s of value.split(';')) {
        const [color, ...pairs] = words(s);
        if (!COLORS.includes(color)) bad(line, s);
        for (const p of pairs) {
          const [a, b] = p.split(/[->]/);
          if (kind === 'graph' && !state.links.some((l) => (l.a === a && l.b === b) || (l.a === b && l.b === a))) bad(line, `no link ${p}`);
          state.edges[`${a}>${b}`] = state.edges[`${b}>${a}`] = color;
        }
      } else bad(line, `unknown word ${key}`);
    }
    state.marks = readMarks(marks, line, expand);
    return { ...state, caption };
  });

  const treeDepth = (f) => Math.max(0, ...f.tree.nodes.map((d) => d.depth));
  const depth = kind === 'tree' ? Math.max(...frames.map(treeDepth)) : 0;
  const pointers = kind === 'array' && frames.some((f) => Object.keys(f.at).length);
  const gridSize = kind === 'grid' ? Math.min(44, (W - 14 - 2 * Math.max(0, ...start.names.map((c) => c.length * 7.5))) / Math.max(...frames.flatMap((f) => f.grid.map((r) => r.length)))) : 0;
  const mainHeight =
    kind === 'array' ? 40 + 18 + (pointers ? 32 : 0)
    : kind === 'tree' ? 44 + depth * 62 + 16
    : kind === 'grid' ? (start.cols.length ? 22 : 4) + Math.max(...frames.map((f) => f.grid.length)) * Math.min(38, gridSize) + 6
    : Math.max(...Object.values(start.places).map((p) => p.y)) + 40;
  const rowCount = Math.max(...frames.map((f) => f.rows.length));
  const height = mainHeight + rowCount * 34 + (frames.some((f) => f.note) ? 28 : 6);

  const draw = (f) => {
    let out = '';
    if (kind === 'array') {
      const w = Math.min(54, (W - 8) / Math.max(1, f.array.length));
      const x0 = (W - w * f.array.length) / 2;
      f.array.forEach((v, i) => {
        out += cell(x0 + i * w, 2, w - 2, 36, v, f.marks[i]) + text(x0 + (i + 0.5) * w - 1, 53, i, 11, ';opacity:.7');
      });
      const by = {};
      for (const [name, i] of Object.entries(f.at)) (by[i] ??= []).push(name);
      for (const [i, names] of Object.entries(by)) {
        const label = names.join(', ');
        const x = Math.min(Math.max(x0 + (Number(i) + 0.5) * w - 1, 6), W - 6);
        const half = label.length * 4 + 2;
        out += `<g class="viz-blue"><path class="viz-head" d="M${n(x)} 58l5 8h-10z"/><text class="viz-note" x="${n(Math.min(Math.max(x, half), W - half))}" y="80" style="font-weight:700">${esc(label)}</text></g>`;
      }
    } else if (kind === 'grid') {
      const w = gridSize;
      const h = Math.min(38, w);
      const left = Math.max(0, ...start.names.map((c) => c.length * 7.5));
      const x0 = (W - w * f.grid[0].length + left) / 2;
      const y0 = start.cols.length ? 22 : 4;
      start.cols.forEach((c, i) => { out += text(x0 + (i + 0.5) * w, 15, show(c), shrink(show(c), w, 13), ';opacity:.8'); });
      start.names.forEach((c, i) => { out += text(x0 - 6, y0 + (i + 0.5) * h + 5, show(c), 12.5, ';opacity:.8;text-anchor:end'); });
      f.grid.forEach((r, i) => r.forEach((v, j) => { out += cell(x0 + j * w, y0 + i * h, w - 2, h - 2, v, f.marks[`${i}:${j}`]); }));
    } else {
      const spots = {};
      let links = f.links;
      if (kind === 'tree') {
        for (const d of f.tree.nodes) spots[`#${d.i}`] = { x: ((d.slot + 0.5) / 2 ** d.depth) * W, y: 24 + d.depth * 62, text: d.value };
        links = f.tree.nodes.filter((d) => d.parent).map((d) => ({ a: `#${d.parent.i}`, b: `#${d.i}`, label: '' }));
      } else Object.assign(spots, f.places);
      const alias = (id) => (kind === 'tree' ? `#${f.tree.at[id].i}` : id);
      const marks = Object.fromEntries(Object.entries(f.marks).map(([k, v]) => [alias(k), v]));
      const labels = Object.fromEntries(Object.entries(f.labels).filter(([k]) => kind !== 'tree' || f.tree.at[k]).map(([k, v]) => [alias(k), v]));
      const edges = Object.fromEntries(Object.entries(f.edges).map(([k, v]) => [k.split('>').map((id) => (kind === 'tree' && f.tree.at[id] ? alias(id) : id)).join('>'), v]));
      const r = kind === 'tree' && depth > 3 ? 15 : 19;
      const half = (s) => Math.max(r, s.length * 4.4 + 6);
      for (const l of links) {
        const a = spots[l.a] ?? bad(l.a, 'link');
        const b = spots[l.b] ?? bad(l.b, 'link');
        const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
        const [ux, uy] = [(b.x - a.x) / len, (b.y - a.y) / len];
        const both = links.some((o) => o !== l && o.a === l.b && o.b === l.a);
        const far = kind === 'graph' && Math.abs(uy) < 0.05 && Object.entries(spots).some(([k, s]) => k !== l.a && k !== l.b && Math.abs(s.y - a.y) < 9 && (s.x - a.x) * (s.x - b.x) < 0);
        const [ox, oy] = both ? [-uy * 6, ux * 6] : [0, 0];
        const ra = Math.abs(ux) > 0.7 ? half(a.text) : r;
        const rb = Math.abs(ux) > 0.7 ? half(b.text) : r;
        const color = edges[`${l.a}>${l.b}`];
        const [x1, y1, x2, y2] = [a.x + ux * (ra + 1) + ox, a.y + uy * (ra + 1) + oy, b.x - ux * (rb + 2) + ox, b.y - uy * (rb + 2) + oy];
        // A link along a row must not run through the nodes in between.
        const path = far ? `M${n(a.x)} ${n(a.y + r + 1)}Q${n((a.x + b.x) / 2)} ${n(a.y + r + 34)} ${n(b.x)} ${n(b.y + r + 3)}` : `M${n(x1)} ${n(y1)}L${n(x2)} ${n(y2)}`;
        out += `<g class="viz-${color ?? 'gray'}"><path d="${path}" style="fill:none;stroke:var(--c);stroke-width:${color ? 3.5 : 1.6}"${l.arrow ? ` marker-end="url(#viz-head-${color ?? 'gray'})"` : ''}/></g>`;
        if (l.label) {
          const [mx, my] = [(x1 + x2) / 2, (y1 + y2) / 2];
          const side = Math.abs(ux) > 0.92 ? [0, -7] : [(uy * ux > 0 ? 1 : -1) * 11, -2];
          out += text(mx + side[0], my + side[1], l.label, 12.5, ';font-weight:600');
        }
      }
      for (const [id, s] of Object.entries(spots)) {
        const color = marks[id];
        const h = half(show(s.text));
        out += `<g class="viz-${color ?? 'gray'}"><rect class="viz-tint" x="${n(s.x - h)}" y="${n(s.y - r)}" width="${n(h * 2)}" height="${r * 2}" rx="${r}" style="stroke:var(--c);stroke-width:${color ? 2.8 : 1.3}"/>${text(s.x, s.y + 5, show(s.text), 14, color ? ';font-weight:700' : '')}</g>`;
        if (labels[id]) out += `<g class="viz-blue"><text class="viz-note" x="${n(s.x)}" y="${n(s.y + r + 13)}" style="font-weight:700">${esc(show(labels[id]))}</text></g>`;
      }
    }
    f.rows.forEach((row, i) => {
      const y = mainHeight + i * 34;
      const name = show(row.name.replace(/ /g, '_'));
      const x0 = Math.max(64, name.length * 7 + 14);
      const w = Math.min((W - x0 - 4) / Math.max(1, row.values.length), Math.max(30, ...row.values.map((v) => v.length * 8.4 + 12)));
      out += text(4, y + 19, name, 13, ';text-anchor:start;font-weight:600');
      row.values.forEach((v, k) => { out += cell(x0 + k * w, y + 1, w - 3, 26, v, 'purple'); });
      if (!row.values.length) out += text(x0, y + 19, 'empty', 12.5, ';text-anchor:start;opacity:.7');
    });
    if (f.note) out += `<g class="viz-green"><text class="viz-note" x="${W / 2}" y="${n(height - 9)}" style="font-weight:700">${esc(f.note)}</text></g>`;
    return out;
  };

  const heads = COLORS.map((c) => `<marker id="viz-head-${c}" class="viz-${c}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="viz-head" d="M0 0L10 5L0 10z"/></marker>`).join('');
  const plain = title.replace(/[`*]/g, '');
  return (
    `<figure class="viz not-content viz-story"><svg class="viz-scene" viewBox="-2 -2 ${W + 4} ${n(height + 4)}" role="img" aria-label="${esc(plain)}"><defs>${heads}</defs>` +
    frames.map((f, i) => `<g class="viz-step" data-step="${i}" data-hi="">${draw(f)}</g>`).join('') +
    `</svg><figcaption>${inline(title)}</figcaption><ol class="viz-captions">${frames.map((f) => `<li>${inline(f.caption)}</li>`).join('')}</ol></figure>`
  );
}
