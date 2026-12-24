#!/usr/bin/env python3
"""A small web shop for practising. It needs only the standard library.

Start it with: python3 shop_api.py   (stop it with Ctrl+C)
It listens on http://127.0.0.1:8000, only on this computer.

GET  /status             always works
GET  /orders?page=1      250 orders in pages of 100, needs the header "Authorization: Bearer blue-key"
GET  /orders/17          one order, needs the key
POST /orders             a new order {"item": "tea", "cups": 2}, needs the key
GET  /flaky              answers 503 two times, then 200, then again from the start
GET  /limited            answers 429 with "Retry-After: 1", then 200, then again from the start
GET  /slow               needs 5 seconds
GET  /html               an error page of a proxy, with the code 502
"""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

KEY = "blue-key"
ITEMS = ["tea", "cake", "soup"]


class Shop(ThreadingHTTPServer):
    """The server with its data."""

    daemon_threads = True

    def __init__(self, port):
        super().__init__(("127.0.0.1", port), Handler)
        self.lock = threading.Lock()
        self.orders = [{"id": n, "item": ITEMS[n % 3], "cups": n % 5 + 1} for n in range(1, 251)]
        self.known_keys = {}
        self.calls = {}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True  # send each piece at once, do not collect

    def answer(self, code, data, headers=None, kind="application/json"):
        body = data.encode() if isinstance(data, str) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        if self.headers.get("Authorization") == f"Bearer {KEY}":
            return True
        self.answer(401, {"error": "a valid key is needed"}, {"WWW-Authenticate": "Bearer"})
        return False

    def count(self, name):
        """Return how often this was called, starting with 1."""
        with self.server.lock:
            self.server.calls[name] = self.server.calls.get(name, 0) + 1
            return self.server.calls[name]

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/status":
            self.answer(200, {"status": "ok", "orders": len(self.server.orders)})
        elif url.path == "/flaky":
            if self.count("flaky") % 3:
                self.answer(503, {"error": "please try again"})
            else:
                self.answer(200, {"status": "ok"})
        elif url.path == "/limited":
            if self.count("limited") % 2:
                self.answer(429, {"error": "too many requests"}, {"Retry-After": "1"})
            else:
                self.answer(200, {"status": "ok"})
        elif url.path == "/slow":
            time.sleep(5)
            self.answer(200, {"status": "ok"})
        elif url.path == "/html":
            self.answer(502, "<html><h1>Bad gateway</h1></html>", kind="text/html")
        elif url.path == "/orders" and self.allowed():
            self.page(parse_qs(url.query))
        elif url.path.startswith("/orders/") and self.allowed():
            number = url.path.removeprefix("/orders/")
            found = [order for order in self.server.orders if str(order["id"]) == number]
            if found:
                self.answer(200, found[0])
            else:
                self.answer(404, {"error": f"there is no order {number}"})
        elif not url.path.startswith("/orders"):
            self.answer(404, {"error": "no such address"})

    def page(self, query):
        number = int(query.get("page", ["1"])[0])
        item = query.get("item", [None])[0]
        orders = [order for order in self.server.orders if item in (None, order["item"])]
        part = orders[(number - 1) * 100 : number * 100]
        more = number * 100 < len(orders)
        suffix = f"&item={item}" if item else ""
        self.answer(200, {"orders": part, "next": f"/orders?page={number + 1}{suffix}" if more else None})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path != "/orders":
            self.answer(404, {"error": "no such address"})
            return
        if not self.allowed():
            return
        try:
            data = json.loads(body)
            order = {"item": str(data["item"]), "cups": int(data["cups"])}
        except (ValueError, KeyError, TypeError):
            self.answer(422, {"error": "expected item and cups"})
            return
        key = self.headers.get("Idempotency-Key")
        with self.server.lock:
            if key in self.server.known_keys:
                self.answer(200, self.server.known_keys[key])
                return
            order["id"] = len(self.server.orders) + 1
            self.server.orders.append(order)
            if key:
                self.server.known_keys[key] = order
        self.answer(201, order, {"Location": f"/orders/{order['id']}"})

    def log_message(self, text, *values):
        if getattr(self.server, "verbose", False):
            print(self.command, self.path, values[1] if len(values) > 1 else "", file=sys.stderr)


def main():
    shop = Shop(8000)
    shop.verbose = True
    print("the shop is open: http://127.0.0.1:8000  (Ctrl+C closes it)")
    try:
        shop.serve_forever()
    except KeyboardInterrupt:
        print("closed")


if __name__ == "__main__":
    main()
