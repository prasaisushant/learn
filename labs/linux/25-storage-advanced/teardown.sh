#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
umount /mnt/lab-raid 2>/dev/null || true
mdadm --quiet --stop /dev/md/lab 2>/dev/null || true
for i in 1 2 3; do losetup -d "/dev/loop4$i" 2>/dev/null || true; done
rm -rf /var/lib/lab-raid
rmdir /mnt/lab-raid 2>/dev/null || true
userdel lab-writer 2>/dev/null || true
echo "Removed the storage lab"
