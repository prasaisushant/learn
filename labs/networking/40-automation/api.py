#!/usr/bin/env python3
"""A tiny REST API that keeps a list of network devices. Only for practice."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "lab-token"
devices = {
    "r1": {"name": "r1", "address": "10.9.0.11", "role": "router", "loopback": "10.255.0.1",
           "links": [{"name": "to-r2", "address": "10.0.12.1/30"}]},
    "r2": {"name": "r2", "address": "10.9.0.12", "role": "router", "loopback": "10.255.0.2",
           "links": [{"name": "to-r1", "address": "10.0.12.2/30"}, {"name": "to-r3", "address": "10.0.23.1/30"}]},
    "r3": {"name": "r3", "address": "10.9.0.13", "role": "router", "loopback": "10.255.0.3",
           "links": [{"name": "to-r2", "address": "10.0.23.2/30"}]},
}


class Api(BaseHTTPRequestHandler):
    def reply(self, code, data=None):
        body = b"" if data is None else (json.dumps(data) + "\n").encode()
        self.send_response(code)
        if data is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def name(self):
        """'/api/devices' gives '', '/api/devices/r1' gives 'r1', everything else gives None."""
        parts = self.path.strip("/").split("/")
        if parts[:2] != ["api", "devices"] or len(parts) > 3:
            return None
        return parts[2] if len(parts) == 3 else ""

    def body(self):
        size = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(size))

    def allowed(self):
        if self.headers.get("Authorization") == f"Bearer {TOKEN}":
            return True
        self.reply(401, {"error": "token missing or wrong"})
        return False

    def do_GET(self):
        name = self.name()
        if name == "":
            self.reply(200, list(devices.values()))
        elif name in devices:
            self.reply(200, devices[name])
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return
        try:
            new = self.body()
            name = new["name"]
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "JSON with a name is needed"})
        if name in devices:
            return self.reply(409, {"error": "exists already"})
        devices[name] = new
        self.reply(201, new)

    def do_PATCH(self):
        if not self.allowed():
            return
        name = self.name()
        if name not in devices:
            return self.reply(404, {"error": "not found"})
        try:
            devices[name].update(self.body())
        except (ValueError, TypeError):
            return self.reply(400, {"error": "JSON is needed"})
        self.reply(200, devices[name])

    def do_DELETE(self):
        if not self.allowed():
            return
        if devices.pop(self.name(), None) is None:
            return self.reply(404, {"error": "not found"})
        self.reply(204)


if __name__ == "__main__":
    ThreadingHTTPServer((sys.argv[1], int(sys.argv[2])), Api).serve_forever()
