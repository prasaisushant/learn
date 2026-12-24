// The cash desk service of this lab. It needs no libraries.
import http from 'node:http';

const port = process.env.PORT ?? 8080;
const log = (msg) => console.log(JSON.stringify({ time: new Date().toISOString(), msg }));
const kept = [];
let stopping = false;

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://till');
  const mb = Number(url.searchParams.get('mb') ?? 50);
  if (url.pathname === '/healthz') return res.end('ok\n');
  if (url.pathname === '/readyz') {
    res.statusCode = stopping ? 503 : 200;
    return res.end(stopping ? 'stopping\n' : 'ready\n');
  }
  if (url.pathname === '/heap') {
    // Objects of the language: they live in the heap.
    for (let i = 0; i < mb * 1024; i++) kept.push(new Array(128).fill(i));
  }
  if (url.pathname === '/buffer') {
    // Raw memory, as used for files and pictures: outside the heap.
    kept.push(Buffer.alloc(mb * 1024 * 1024, 1));
  }
  if (url.pathname === '/pay') {
    // A payment takes 3 seconds.
    log('payment started');
    await new Promise((r) => setTimeout(r, 3000));
    log('payment finished');
    return res.end('paid\n');
  }
  const m = process.memoryUsage();
  const size = (n) => Math.round(n / 1024 / 1024) + ' MB';
  res.end(`rss ${size(m.rss)}, heap ${size(m.heapUsed)}, buffers ${size(m.arrayBuffers)}\n`);
});

server.listen(port, () => log(`till listening on ${port}`));

if (process.env.GRACEFUL === 'yes') {
  process.on('SIGTERM', () => {
    log('SIGTERM: no new guests, finishing open payments');
    stopping = true;
    server.close(() => {
      log('all done');
      process.exit(0);
    });
  });
}
