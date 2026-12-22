#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl stop lab-writer 2>/dev/null
umount /mnt/lab-files
rmdir /mnt/lab-files
rm -f /var/lib/lab-files.img
echo "Removed the lab filesystem"
