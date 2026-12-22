#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-cache 2>/dev/null || true
rm -rf /opt/lab-mem /dev/shm/lab-export.tmp
echo "Removed the memory lab"
