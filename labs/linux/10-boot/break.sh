#!/usr/bin/env bash
# Break-fix scenario. Take a VM snapshot first. Do not read this before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -e /etc/fstab.lab-backup ] || cp /etc/fstab /etc/fstab.lab-backup
mkdir -p /data
echo 'UUID=11111111-2222-3333-4444-555555555555 /data ext4 defaults 0 2' >> /etc/fstab
systemctl daemon-reload
echo "Broken. Reboot, then get the machine back using its console."
