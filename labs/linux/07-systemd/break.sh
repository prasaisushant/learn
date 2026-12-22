#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-web lab-prepare
rm -rf /srv/lab-web
mkdir -p /etc/systemd/system/lab-web.service.d
cat > /etc/systemd/system/lab-web.service.d/override.conf <<'EOF'
[Unit]
After=
Requires=
StartLimitIntervalSec=60
StartLimitBurst=3
[Service]
RestartSec=100ms
EnvironmentFile=/etc/lab-web.env
ExecStart=
ExecStart=/usr/bin/python3 -m http.server ${LAB_PORT}
EOF
echo 'LAB_PORT="8O80"' > /etc/lab-web.env
systemctl daemon-reload
systemctl start lab-web 2>/dev/null || true
sleep 4
echo "Broken. http://localhost:8080/ does not answer."
