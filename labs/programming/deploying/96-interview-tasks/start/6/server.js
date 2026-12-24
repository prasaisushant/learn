const server = require('node:http').createServer((req, res) => setTimeout(() => res.end('paid\n'), 3000));
server.listen(3000);
process.on('SIGTERM', () => { console.log('closing'); server.close(() => process.exit(0)); });
