#!/usr/bin/env python3
"""A web server for the load balancer lab.

Usage: server.py NAME PORT
/          says the name and who asked
/health    200 while the file /run/netlab/sick-NAME does not exist, otherwise 500
"""
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAME = sys.argv[1]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        sick = os.path.exists(f"/run/netlab/sick-{NAME}")
        if self.path == "/slow":
            time.sleep(3)
        status = 500 if sick else 200
        text = f"{NAME}: database error\n" if sick else f"hello from {NAME}, you are {self.headers.get('X-Forwarded-For') or self.client_address[0]}\n"
        if self.path not in ("/", "/health", "/slow") and not sick:
            status, text = 404, f"{NAME}: not found\n"
        self.send_response(status)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    do_HEAD = do_GET


ThreadingHTTPServer(("", int(sys.argv[2])), Handler).serve_forever()
