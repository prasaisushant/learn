// The order service. It asks the stock service for each order.
const http = require('node:http');
const agent = new http.Agent({ keepAlive: true, maxSockets: Number(process.env.STOCK_CONNECTIONS || 1) });
http.createServer((req, res) => {
  http.get({ host: 'task8-stock', port: 4000, agent }, (r) => { res.statusCode = r.statusCode; r.pipe(res); });
}).listen(3000);
