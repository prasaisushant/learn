#!/usr/bin/env bash
# Creates a small ext4 filesystem in a file and mounts it at /mnt/lab-files.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
img=/var/lib/lab-files.img
truncate -s 64M "$img"
mkfs.ext4 -q -F -N 1024 "$img"        # only 1024 inodes, so they run out early
mkdir -p /mnt/lab-files
mount -o loop "$img" /mnt/lab-files
chown "${SUDO_USER:-root}" /mnt/lab-files
echo "Mounted /mnt/lab-files"
