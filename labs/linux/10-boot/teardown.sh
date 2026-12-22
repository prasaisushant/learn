#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -e /etc/fstab.lab-backup ] && mv /etc/fstab.lab-backup /etc/fstab
rmdir /data 2>/dev/null
rm -f /etc/default/grub.d/99-lab.cfg
update-grub 2>/dev/null
systemctl daemon-reload
echo "Restored /etc/fstab and the GRUB settings"
