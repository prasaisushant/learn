import http from 'node:http';

const port = process.env.PORT ?? 8080;

http
  .createServer((req, res) => {
    res.end('stamps: 10 coffees = 1 free\n');
  })
  .listen(port, () => console.log(`stamps listening on ${port}`));

process.on('SIGTERM', () => process.exit(0));
