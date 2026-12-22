#!/usr/bin/env bash
# Creates two 512 MB virtual disks and attaches them as loop devices.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v pvcreate >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq -o DPkg::Lock::Timeout=300 lvm2 >/dev/null
for n in 1 2; do
  img=/var/lib/lab-disk$n.img
  [ -e "$img" ] || truncate -s 512M "$img"
  losetup -j "$img" | grep -q . || losetup -f "$img"
done
losetup -a | grep lab-disk
