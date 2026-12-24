// A tiny server that shows the event loop. /wait waits, /work calculates, / answers at once.
const http = require('node:http');
http.createServer((request, response) => {
  if (request.url === '/wait') {
    setTimeout(() => response.end('waited 3 seconds\n'), 3000);
  } else if (request.url === '/work') {
    const end = Date.now() + 3000;
    while (Date.now() < end) { /* busy: nothing else can run */ }
    response.end('calculated for 3 seconds\n');
  } else {
    response.end('hello\n');
  }
}).listen(3000);
