// Takes orders for gingerbread. Version 1 knows the column "name", version 2 both, version 3 only "guest".
const http = require('node:http');
const os = require('node:os');
const { Pool } = require('pg');

const VERSION = process.env.VERSION;
const db = new Pool({ max: Number(process.env.DB_POOL || 5), connectionTimeoutMillis: 2000 });
db.on('error', (e) => console.error(`database: ${e.message}`));

const INSERT = {
  1: 'insert into orders (name) values ($1)',
  2: 'insert into orders (name, guest) values ($1, $1)',
  3: 'insert into orders (guest) values ($1)',
}[VERSION];
const memory = [];

const server = http.createServer(async (req, res) => {
  try {
    if (req.url === '/live') return res.end('alive\n');
    if (req.url === '/ready') { await db.query('select 1'); return res.end('ready\n'); }
    if (req.url === '/order') { await db.query(INSERT, ['Lena']); return res.end(`v${VERSION}\n`); }
    if (req.url === '/eat') { memory.push(Buffer.alloc(100 * 1024 * 1024, 1)); return res.end('+100 MB\n'); }
    res.end(`gingerbread v${VERSION} from ${os.hostname()}\n`);
  } catch (e) {
    console.error(`${req.url}: ${e.message}`);
    res.writeHead(500).end(`${e.message}\n`);
  }
});

console.log('heating the oven, 5 seconds');
setTimeout(() => server.listen(8000, () => console.log('ready for guests')), 5000);

process.on('SIGTERM', () => {
  console.log('SIGTERM: finishing the open orders');
  server.close(async () => { await db.end(); process.exit(0); });
});
