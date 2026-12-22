#!/usr/bin/env bash
# Installs a small two-part application: lab-shop (web, port 8088) and its data directory.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
id labshop >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin labshop
install -d /opt/lab-shop /etc/lab-shop
truncate -s 48M /var/lib/lab-shop.img
mkfs.ext4 -q -F /var/lib/lab-shop.img
mkdir -p /srv/lab-shop
mount -o loop /var/lib/lab-shop.img /srv/lab-shop
install -d -o labshop -g labshop /srv/lab-shop/orders
printf 'host=shop.lab.internal\nport=8088\n' > /etc/lab-shop/app.conf
grep -q shop.lab.internal /etc/hosts || echo '127.0.0.1 shop.lab.internal' >> /etc/hosts
cat > /opt/lab-shop/app.py <<'EOF'
import http.server, os, time
conf = dict(l.strip().split("=") for l in open("/etc/lab-shop/app.conf"))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            p = f"/srv/lab-shop/orders/{time.time_ns()}"
            with open(p, "wb") as f:
                f.write(b"order" * 1000); f.flush(); os.fsync(f.fileno())
            os.unlink(p); code, body = 200, b"order saved\n"
        except OSError as e:
            print("cannot save order:", e, flush=True)
            code, body = 500, b"cannot save order\n"
        self.send_response(code); self.end_headers(); self.wfile.write(body)
http.server.HTTPServer((conf["host"], int(conf["port"])), H).serve_forever()
EOF
cat > /etc/systemd/system/lab-shop.service <<'EOF'
[Unit]
Description=Lab shop
After=network.target
[Service]
User=labshop
ExecStart=/usr/bin/python3 /opt/lab-shop/app.py
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now --quiet lab-shop
echo "Ready. Try: curl http://shop.lab.internal:8088/"
