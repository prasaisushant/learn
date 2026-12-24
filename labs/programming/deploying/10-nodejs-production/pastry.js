// The pastry service. It has three faults. Do not read the code before you have tried to find them from outside.
const http = require('node:http');
const { pbkdf2Sync } = require('node:crypto');

class PriceTag { constructor(n) { this.n = n; this.text = `price tag ${n}`; } }
const tags = new Map();

function checkVoucher() {
  return pbkdf2Sync('voucher', 'salt', 1_500_000, 64, 'sha512').toString('hex').slice(0, 8);
}
function makeTags() {
  for (let i = 0; i < 20000; i++) tags.set(tags.size, new PriceTag(i));
  return 'cake 4.20\n';
}

const server = http.createServer((request, response) => {
  if (request.url === '/voucher') response.end(`voucher ${checkVoucher()} is valid\n`);
  else if (request.url === '/cake') response.end(makeTags());
  else response.end('open\n');
});
server.listen(8080, () => console.log('pastry service is listening'));

const baker = setInterval(() => {}, 60_000); // asks the baker every minute
process.on('SIGTERM', () => {
  console.log('SIGTERM: closing');
  server.close(() => console.log('server closed'));
});
process.on('SIGINT', () => process.exit(0)); // for the diagnosis: writes the CPU profile
