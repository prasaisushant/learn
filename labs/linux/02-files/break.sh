#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
d=/mnt/lab-files
mountpoint -q "$d" || { echo "Run setup.sh first" >&2; exit 1; }
mkdir -p "$d/app/log" "$d/app/sessions"
systemd-run --quiet --unit=lab-writer --collect python3 -c '
import os, time
f = open("/mnt/lab-files/app/log/app.log", "wb", buffering=0)
f.write(b"x" * 40 * 1024 * 1024)
os.unlink("/mnt/lab-files/app/log/app.log")
time.sleep(86400)
'
sleep 2
i=0
while : > "$d/app/sessions/s$i" 2>/dev/null; do i=$((i + 1)); done 2>/dev/null
echo "Broken. The application cannot write to $d/app."
