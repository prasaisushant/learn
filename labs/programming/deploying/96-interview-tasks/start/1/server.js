const { createServer } = require('node:http');
const ms = require('ms');
if (!process.env.CAFE) { console.error('CAFE is not set'); process.exit(1); }
const started = Date.now();
const server = createServer((req, res) => res.end(`${process.env.CAFE}, up for ${ms(Date.now() - started)}\n`));
server.listen(process.env.PORT || 3000, () => console.log('listening'));
process.on('SIGTERM', () => server.close(() => process.exit(0)));
