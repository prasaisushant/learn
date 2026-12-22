#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -x /usr/local/sbin/lab-box ] || { echo "Run setup.sh first" >&2; exit 1; }
[ -e /run/lab-box.pid ] || lab-box start >/dev/null
pid=$(cat /run/lab-box.pid)
echo 2 > /sys/fs/cgroup/lab-box/pids.max
nsenter -t "$pid" -n ip link set eth0 down
echo "Broken. Try: sudo lab-box exec sh -c 'ls /; ping -c 1 -W 2 10.77.0.1'"
