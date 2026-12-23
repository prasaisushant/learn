#!/usr/bin/env python3
"""A very small SMTP and POP3 server for the lab. Not for real use.

Usage: mailserver.py DOMAIN USER [USER...]
Takes mail for USER@DOMAIN on port 25 and hands it out over POP3 on port 110 (password: secret).
"""
import socketserver
import sys
import threading
import time

DOMAIN, USERS = sys.argv[1], sys.argv[2:]
BOX = {user: [] for user in USERS}


def log(*words):
    print(*words, flush=True)


class Session(socketserver.StreamRequestHandler):
    def say(self, line):
        self.wfile.write(line.encode() + b"\r\n")

    def hear(self):
        return self.rfile.readline().decode(errors="replace").rstrip("\r\n")

    def text(self):
        lines = []
        while (line := self.hear()) != ".":
            lines.append(line[1:] if line.startswith("..") else line)
        return lines


class Smtp(Session):
    def handle(self):
        self.say(f"220 mail.{DOMAIN} ESMTP lab")
        sender, to, name = None, [], "?"
        while line := self.hear():
            word = line.split(" ")[0].upper()
            if word in ("HELO", "EHLO"):
                name = line[5:]
                self.say(f"250 mail.{DOMAIN}")
            elif line.upper().startswith("MAIL FROM:"):
                sender = line[10:].split()[0].strip("<>")
                self.say("250 2.1.0 OK")
            elif line.upper().startswith("RCPT TO:"):
                address = line[8:].split()[0].strip("<>").lower()
                user, _, domain = address.partition("@")
                if domain != DOMAIN:
                    log(f"rejected {address}: relay access denied")
                    self.say("554 5.7.1 Relay access denied")
                elif user not in BOX:
                    log(f"rejected {address}: no such user")
                    self.say("550 5.1.1 No such user here")
                else:
                    to.append(user)
                    self.say("250 2.1.5 OK")
            elif word == "DATA" and to:
                self.say("354 End data with <CR><LF>.<CR><LF>")
                stamp = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())
                head = [
                    f"Return-Path: <{sender}>",
                    f"Received: from {name} ({self.client_address[0]}) by mail.{DOMAIN}; {stamp}",
                ]
                mail = head + self.text()
                for user in to:
                    BOX[user].append(mail)
                log(f"accepted from=<{sender}> to={','.join(to)} client={self.client_address[0]}")
                self.say("250 2.0.0 Queued")
                to = []
            elif word == "QUIT":
                self.say("221 2.0.0 Bye")
                return
            else:
                self.say("503 5.5.1 Bad sequence of commands")


class Pop3(Session):
    def handle(self):
        self.say("+OK lab POP3 ready")
        user, box = None, None
        while line := self.hear():
            word, _, rest = line.partition(" ")
            word = word.upper()
            if word == "USER":
                user = rest
                self.say("+OK")
            elif word == "PASS":
                box = BOX.get(user) if rest == "secret" else None
                self.say("+OK logged in" if box is not None else "-ERR wrong user or password")
            elif word == "QUIT":
                self.say("+OK bye")
                return
            elif box is None:
                self.say("-ERR log in first")
            elif word == "LIST":
                self.say(f"+OK {len(box)} messages")
                for number, mail in enumerate(box, 1):
                    self.say(f"{number} {sum(len(x) + 2 for x in mail)}")
                self.say(".")
            elif word == "RETR" and rest.isdigit() and 0 < int(rest) <= len(box):
                self.say("+OK")
                for x in box[int(rest) - 1]:
                    self.say("." + x if x.startswith(".") else x)
                self.say(".")
            else:
                self.say("-ERR unknown command")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Server(("", 110), Pop3).serve_forever, daemon=True).start()
Server(("", 25), Smtp).serve_forever()
