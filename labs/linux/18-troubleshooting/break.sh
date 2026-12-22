#!/usr/bin/env bash
# Final break-fix. Five faults at once. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-shop
sed -i 's/^127.0.0.1 shop.lab.internal/203.0.113.10 shop.lab.internal/' /etc/hosts
chown root:root /srv/lab-shop/orders
systemd-run --quiet --unit=lab-metrics --collect python3 -c '
import os, time
f = open("/srv/lab-shop/.metrics", "wb", buffering=0)
try:
    while True: f.write(b"x" * 65536)
except OSError: pass
os.unlink("/srv/lab-shop/.metrics")
time.sleep(86400)'
systemd-run --quiet --unit=lab-legacy --collect python3 -m http.server 8088 --bind 127.0.0.1 --directory /var/empty
chmod 600 /etc/lab-shop/app.conf
sleep 3
systemctl start lab-shop || true
echo "Broken. 'curl http://shop.lab.internal:8088/' must print: order saved"
