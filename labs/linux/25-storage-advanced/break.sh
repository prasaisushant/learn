#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
mountpoint -q /mnt/lab-raid || { echo "Run setup.sh first" >&2; exit 1; }
mdadm --quiet /dev/md/lab --fail /dev/loop42
setquota -u lab-writer 1M 2M 0 0 /mnt/lab-raid 2>/dev/null
echo "Broken. Try: sudo -u lab-writer dd if=/dev/zero of=/mnt/lab-raid/data/new bs=1M count=20"
