#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -d /opt/lab-mem ] || { echo "Run setup.sh first" >&2; exit 1; }
systemctl stop lab-cache lab-report 2>/dev/null || true
systemd-run -q --collect --unit=lab-cache --property=Description="Lab cache" \
  python3 /opt/lab-mem/hold.py 2000 250
head -c 400M /dev/zero > /dev/shm/lab-export.tmp
echo "Broken. Compare 'free -m' with the processes in 'top'."
