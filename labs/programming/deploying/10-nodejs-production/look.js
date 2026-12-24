// Prints the most important lines of a .heapsnapshot or a .cpuprofile file.
// Usage: node look.js FILE
const fs = require('node:fs');
const data = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const sums = new Map();
const add = (name, count, size) => {
  const s = sums.get(name) ?? { count: 0, size: 0 };
  s.count += count; s.size += size; sums.set(name, s);
};

function print(a, b, c, show) {
  console.log(a.padStart(8), b.padStart(9), ' ' + c);
  [...sums].sort((x, y) => y[1].size - x[1].size).slice(0, 6)
    .forEach(([name, s]) => console.log(show(s).padStart(8), String(s.count).padStart(9), ' ' + name));
}

if (data.snapshot) {
  const { node_fields: fields, node_types: types } = data.snapshot.meta;
  const [type, name, size] = ['type', 'name', 'self_size'].map((f) => fields.indexOf(f));
  for (let i = 0; i < data.nodes.length; i += fields.length) {
    const kind = types[0][data.nodes[i + type]];
    add(kind === 'object' ? data.strings[data.nodes[i + name]] : `(${kind})`, 1, data.nodes[i + size]);
  }
  print('MB', 'number', 'class', (s) => (s.size / 1048576).toFixed(1));
} else {
  const step = (data.endTime - data.startTime) / data.samples.length / 1000;
  for (const n of data.nodes) {
    const f = n.callFrame;
    const place = f.url ? ` ${f.url.replace('file://', '')}:${f.lineNumber + 1}` : '';
    add(`${f.functionName || '(no name)'}${place}`, n.hitCount, n.hitCount * step);
  }
  print('ms', 'samples', 'function', (s) => String(Math.round(s.size)));
}
