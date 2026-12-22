#!/usr/bin/env bash
# Prepares a tiny image and the script lab-box, which starts a container without Docker.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -x /usr/bin/busybox ] || { echo "Install first: sudo apt install busybox-static" >&2; exit 1; }
base=/var/lib/lab-box
mkdir -p "$base"/image/{bin,etc,proc,tmp} "$base"/{upper,work,root}
cp /usr/bin/busybox "$base/image/bin/"
for c in sh ls ps cat echo hostname ip ping sleep mount umount touch rm id mkdir free; do
  ln -sf busybox "$base/image/bin/$c"
done
echo "from the image" > "$base/image/etc/motd"
install -m 755 "$(dirname "$0")/lab-box" /usr/local/sbin/lab-box
echo "Ready. Run: sudo lab-box start; sudo lab-box exec sh"
