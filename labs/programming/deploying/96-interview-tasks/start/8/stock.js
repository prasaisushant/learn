// The stock service. A foreign team runs it. It allows 6 requests at the same time.
const http = require('node:http');
let open = 0;
http.createServer((req, res) => {
  if (open >= 6) { res.statusCode = 503; return res.end('too many at once\n'); }
  open++;
  setTimeout(() => { open--; res.end('in stock\n'); }, 300);
}).listen(4000);
