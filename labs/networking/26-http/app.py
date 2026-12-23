#!/usr/bin/env python3
"""A small application for the HTTP lab: JSON, login with a cookie, a slow page, an error, and big uploads.

Usage: app.py PORT
"""
import json
import sys
import time
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SESSIONS = {}
ORDERS = [{"id": 1, "item": "cable", "count": 3}]


class App(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, status, data, headers=()):
        body = (json.dumps(data) + "\n").encode() if data is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_GET(self):
        if self.path == "/api/orders":
            self.reply(HTTPStatus.OK, ORDERS, [("Cache-Control", "no-store")])
        elif self.path == "/api/headers":
            self.reply(HTTPStatus.OK, dict(self.headers))
        elif self.path == "/api/me":
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            user = SESSIONS.get(cookie["session"].value) if "session" in cookie else None
            if user:
                self.reply(HTTPStatus.OK, {"user": user})
            else:
                self.reply(HTTPStatus.UNAUTHORIZED, {"error": "please log in"})
        elif self.path == "/api/slow":
            time.sleep(5)
            self.reply(HTTPStatus.OK, {"done": True})
        elif self.path == "/api/error":
            self.reply(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "something broke in the program"})
        else:
            self.reply(HTTPStatus.NOT_FOUND, {"error": "no such address"})

    def do_POST(self):
        data = self.body()
        if self.path == "/api/login":
            session = str(len(SESSIONS) + 1001)
            SESSIONS[session] = "anna"
            self.reply(HTTPStatus.OK, {"hello": "anna"}, [("Set-Cookie", f"session={session}; HttpOnly; SameSite=Lax; Path=/")])
        elif self.path == "/api/orders":
            try:
                order = {"id": len(ORDERS) + 1, **json.loads(data)}
            except ValueError:
                self.reply(HTTPStatus.BAD_REQUEST, {"error": "this is not JSON"})
                return
            ORDERS.append(order)
            self.reply(HTTPStatus.CREATED, order, [("Location", f"/api/orders/{order['id']}")])
        else:
            self.reply(HTTPStatus.NOT_FOUND, {"error": "no such address"})


ThreadingHTTPServer(("", int(sys.argv[1])), App).serve_forever()
