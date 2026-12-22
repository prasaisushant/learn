#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
echo "limit=2000" > /etc/lab-trace/app.conf
chmod 600 /etc/lab-trace/app.conf
printf '#!/bin/sh\nulimit -n 256\nexec /usr/bin/python3 -I /opt/lab-trace/app.py\n' > /usr/local/bin/lab-app
echo "Broken. As a normal user, lab-app prints only: startup failed"
