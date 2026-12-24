// The order service of the market café. No packages, only Node.js.
const http = require('node:http');
const { monitorEventLoopDelay } = require('node:perf_hooks');
const { Worker, isMainThread, parentPort } = require('node:worker_threads');

// Pure calculation for about one second.
function makeReport() {
  const end = Date.now() + 1000;
  let pairs = 0;
  while (Date.now() < end) pairs += 1;
  return 'report ready\n';
}

if (!isMainThread) {
  parentPort.postMessage(makeReport());
} else {
  const delay = monitorEventLoopDelay({ resolution: 10 });
  delay.enable();

  class Line { constructor(cups) { this.item = 'coffee'; this.cups = cups; } }
  class Receipt { constructor() { this.time = new Date(); this.lines = []; } }
  const receipts = [];                       // never emptied: the leak
  function keepReceipt() {
    const receipt = new Receipt();
    for (let cups = 0; cups < 20000; cups++) receipt.lines.push(new Line(cups));
    receipts.push(receipt);
  }

  const routes = {
    '/': () => 'open\n',
    '/order': () => { keepReceipt(); return `${receipts.length} receipts\n`; },
    '/report': () => makeReport(),
    '/report-worker': () => new Promise((resolve, reject) => {
      new Worker(__filename).once('message', resolve).once('error', reject);
    }),
    '/slow': () => new Promise((resolve) => setTimeout(resolve, 3000, 'slow order done\n')),
    '/lost': () => { Promise.reject(new Error('printer is offline')); return 'sent to the printer\n'; },
    '/metrics': () => {
      const m = process.memoryUsage();
      const text = `heap_used_mb ${Math.round(m.heapUsed / 1048576)}\nrss_mb ${Math.round(m.rss / 1048576)}\n`
        + `loop_delay_max_ms ${Math.round(delay.max / 1e6)}\n`;
      delay.reset();
      return text;
    },
  };

  const server = http.createServer(async (request, response) => {
    const route = routes[request.url];
    if (!route) { response.statusCode = 404; response.end('not found\n'); return; }
    response.end(await route());
  });
  server.keepAliveTimeout = Number(process.env.KEEP_ALIVE_MS ?? 5000);
  server.listen(8080, () => console.log(`process ${process.pid} is listening`));

  process.on('SIGTERM', () => {
    console.log('SIGTERM: no new guests');
    server.close(() => { console.log('all served, bye'); process.exit(0); });
  });
}
