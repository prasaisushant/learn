#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -e /opt/lab-cg/eat.py ] || { echo "Run setup.sh first" >&2; exit 1; }
cat > /etc/systemd/system/lab-batch.slice <<'EOF'
[Slice]
MemoryMax=80M
EOF
cat > /etc/systemd/system/lab-api.service <<'EOF'
[Unit]
Description=Lab API
[Service]
Slice=lab-batch.slice
ExecStart=/usr/bin/python3 /opt/lab-cg/eat.py 120
MemoryMax=300M
Restart=always
RestartSec=3
StandardOutput=null
EOF
systemctl daemon-reload
systemctl start lab-api
sleep 6
echo "Broken. lab-api restarts again and again. Its MemoryMax is 300M and it needs about 130M."
