// The price service of all Blue Cup cafés.
const http = require('node:http');
const qs = require('qs');
const prices = require('./prices.json');

const { PORT = 8000, STAGE = 'laptop', COMMIT = 'unknown', CURRENCY } = process.env;
if (!CURRENCY) {
  console.error('CURRENCY is not set');
  process.exit(1);
}

function total(order) {
  let cents = 0;
  for (const [name, count] of Object.entries(order)) cents += prices[name] * Number(count);
  return cents;
}

if (require.main === module) {
  const server = http.createServer((req, res) => {
    const [path, query] = req.url.split('?');
    if (path === '/health') return res.end('ok\n');
    if (path === '/total') return res.end(`${(total(qs.parse(query)) / 100).toFixed(2)} ${CURRENCY}\n`);
    res.end(`prices, commit ${COMMIT}, stage ${STAGE}\n`);
  });
  server.listen(PORT, () => console.log(`listening on ${PORT}`));
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}

module.exports = { total };
