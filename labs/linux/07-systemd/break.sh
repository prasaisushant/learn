#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-web lab-prepare
rm -rf /srv/lab-web
sed -i '/^Requires=lab-prepare/d; s/^After=.*/After=network.target/' /etc/systemd/system/lab-web.service
mkdir -p /etc/systemd/system/lab-web.service.d
cat > /etc/systemd/system/lab-web.service.d/override.conf <<'EOF'
[Unit]
StartLimitIntervalSec=60
StartLimitBurst=3
[Service]
RestartSec=100ms
ExecStart=
ExecStart=/usr/local/bin/python3 -m http.server 8080
EOF
systemctl daemon-reload
systemctl start lab-web 2>/dev/null || true
sleep 4
echo "Broken. http://localhost:8080/ does not answer."
