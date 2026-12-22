#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-fw-80 lab-fw-8080 2>/dev/null
for n in client server; do ip netns del $n 2>/dev/null; done
rm -rf /srv/lab-fw
echo "Removed the lab network"
