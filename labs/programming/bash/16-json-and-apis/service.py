#!/usr/bin/env python3
"""A small web service for the lab. It keeps everything in memory. Use: python3 service.py PORT"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ORDERS = [
    {"nr": "BC-1", "customer": "Omar", "total": 1240, "paid": True},
    {"nr": "BC-2", "customer": "Hotel Sun, Harbour", "total": 9800, "paid": False},
    {"nr": "BC-3", "customer": "Anna Maria", "total": 640, "paid": True},
    {"nr": "BC-4", "customer": 'The "Old" Mill', "total": 3050, "paid": False},
    {"nr": "BC-5", "customer": "Þórdís", "total": 450, "paid": False},
]
PAGE = 2
shaky = 0


class Service(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, code, data, kind="application/json"):
        body = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        body = (body + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global shaky
        path, _, query = self.path.partition("?")
        if path == "/health":
            self.answer(200, {"status": "ok"})
        elif path == "/orders":
            page = int(query.removeprefix("page=") or 1)
            part = ORDERS[(page - 1) * PAGE : page * PAGE]
            more = page * PAGE < len(ORDERS)
            url = f"http://{self.headers['Host']}/orders?page={page + 1}"
            self.answer(200, {"orders": part, "next": url if more else None})
        elif path.startswith("/orders/"):
            found = [o for o in ORDERS if o["nr"] == "BC-" + path.removeprefix("/orders/")]
            if found:
                self.answer(200, found[0])
            else:
                self.answer(404, {"error": "no such order"})
        elif path == "/slow":
            time.sleep(3)
            self.answer(200, {"status": "late"})
        elif path == "/shaky":
            shaky += 1
            if shaky % 3:
                self.answer(503, {"error": "busy"})
            else:
                self.answer(200, {"status": "ok", "try": shaky})
        elif path == "/me":
            if self.headers.get("Authorization") == "Bearer s3cret-t0ken":
                self.answer(200, {"user": "lena"})
            else:
                self.answer(401, {"error": "who are you?"})
        elif path == "/html":
            self.answer(200, "<html><body>Please log in</body></html>", "text/html")
        elif path == "/odd":
            self.answer(200, {"total": "many"})
        else:
            self.answer(404, {"error": "unknown path"})

    def do_POST(self):
        text = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            data = json.loads(text)
            order = {"nr": f"BC-{len(ORDERS) + 1}", "customer": str(data["customer"]),
                     "total": int(data["total"]), "paid": False}
        except (ValueError, KeyError, TypeError):
            self.answer(400, {"error": "not a valid order"})
            return
        ORDERS.append(order)
        self.answer(201, order)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Service).serve_forever()
