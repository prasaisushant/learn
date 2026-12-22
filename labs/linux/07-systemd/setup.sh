#!/usr/bin/env bash
# Installs a small web service, lab-web, and a preparation unit it depends on.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
cat > /etc/systemd/system/lab-prepare.service <<'EOF'
[Unit]
Description=Prepare content for the lab web server
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh -c 'mkdir -p /srv/lab-web && echo "hello from lab-web" > /srv/lab-web/index.html'
EOF
cat > /etc/systemd/system/lab-web.service <<'EOF'
[Unit]
Description=Lab web server
Requires=lab-prepare.service
After=lab-prepare.service network.target

[Service]
DynamicUser=yes
WorkingDirectory=/srv/lab-web
ExecStart=/usr/bin/python3 -m http.server 8080
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now lab-web.service
echo "Try: curl http://localhost:8080/"
