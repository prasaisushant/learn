#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
umount /mnt/lab-data 2>/dev/null
sed -i '/lab-data/d' /etc/fstab
systemctl daemon-reload
vgremove -f -y lab >/dev/null 2>&1
for n in 1 2; do
  for d in $(losetup -j /var/lib/lab-disk$n.img | cut -d: -f1); do losetup -d "$d"; done
  rm -f /var/lib/lab-disk$n.img
done
rmdir /mnt/lab-data 2>/dev/null
echo "Removed the lab disks"
