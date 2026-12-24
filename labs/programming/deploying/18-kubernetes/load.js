// 50 orders each second, each one with a new connection. Prints a summary when it gets SIGTERM.
const http = require('node:http');
const count = {};
const add = (what) => { count[what] = (count[what] || 0) + 1; };
setInterval(() => {
  http.get({ host: '127.0.0.1', port: 8180, path: '/order', agent: false, timeout: 5000 }, (res) => {
    let text = '';
    res.on('data', (d) => { text += d; });
    res.on('end', () => add(res.statusCode === 200 ? `good, ${text.trim()}` : `BAD, ${res.statusCode} ${text.trim()}`));
  }).on('timeout', function () { this.destroy(new Error('timeout')); }).on('error', (e) => add(`BAD, ${e.code || e.message}`));
}, 20);
process.on('SIGTERM', () => {
  for (const what of Object.keys(count).sort()) console.log(String(count[what]).padStart(6), what);
  process.exit(0);
});
