#!/usr/bin/env bash
# Creates a mirror from two files, with a third one as a spare part.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
for tool in mdadm setquota; do
  command -v "$tool" >/dev/null || { echo "Install first: sudo apt install mdadm quota" >&2; exit 1; }
done
dir=/var/lib/lab-raid
mkdir -p "$dir" /mnt/lab-raid
for i in 1 2 3; do
  truncate -s 200M "$dir/disk$i.img"
  losetup "/dev/loop4$i" "$dir/disk$i.img"
done
mdadm --quiet --create /dev/md/lab --level=1 --raid-devices=2 --metadata=1.2 --run /dev/loop41 /dev/loop42
udevadm settle
mkfs.ext4 -q -O quota /dev/md/lab
mount -o usrquota /dev/md/lab /mnt/lab-raid
id lab-writer >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin lab-writer
install -d -o lab-writer /mnt/lab-raid/data
echo "Mirror /dev/md/lab is mounted on /mnt/lab-raid. Spare part: /dev/loop43"
