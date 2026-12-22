#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
# Run after setup.sh. It wipes the two lab disks only.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
umount /mnt/lab-data 2>/dev/null || true
vgremove -f -y lab >/dev/null 2>&1 || true
d1=$(losetup -j /var/lib/lab-disk1.img | cut -d: -f1 | head -1)
d2=$(losetup -j /var/lib/lab-disk2.img | cut -d: -f1 | head -1)
wipefs -a -q "$d1" "$d2"
vgcreate -y -q lab "$d1" "$d2" >/dev/null
lvcreate -y -q -L 200M -n data lab >/dev/null
mkfs.ext4 -q /dev/lab/data
mkdir -p /mnt/lab-data
sed -i '/lab-data/d' /etc/fstab
echo "UUID=$(blkid -s UUID -o value /dev/lab/data) /mnt/lab-data ext4 defaults,ro,nofail 0 2" >> /etc/fstab
systemctl daemon-reload
mount /mnt/lab-data
mount -o remount,rw /mnt/lab-data
dd if=/dev/zero of=/mnt/lab-data/old.bin bs=1M count=150 status=none
lvextend -q -L 700M /dev/lab/data >/dev/null
mount -o remount,ro /mnt/lab-data
echo "Broken. The volume was extended to 700 MB, but nobody can write 300 MB to /mnt/lab-data."
