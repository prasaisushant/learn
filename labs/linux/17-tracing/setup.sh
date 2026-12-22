#!/usr/bin/env bash
# Installs lab-app, a program with unhelpful error messages.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
install -d /opt/lab-trace /etc/lab-trace
echo "limit=5" > /etc/lab-trace/app.conf
cat > /opt/lab-trace/app.py <<'EOF'
import sys
try:
    conf = dict(l.strip().split("=") for l in open("/etc/lab-trace/app.conf"))
    files = [open("/etc/hostname") for _ in range(int(conf["limit"]))]
    print("started with", len(files), "files")
except Exception:
    print("startup failed")
    sys.exit(1)
EOF
printf '#!/bin/sh\nexec /usr/bin/python3 -I /opt/lab-trace/app.py\n' > /usr/local/bin/lab-app
chmod 755 /usr/local/bin/lab-app
echo "Ready. Try: lab-app"
