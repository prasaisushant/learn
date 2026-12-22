#!/usr/bin/env bash
# Puts a process in state D by writing to a frozen filesystem.
# Usage: sudo ./dstate.sh start | stop
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
img=/var/lib/lab-dstate.img; m=/mnt/lab-dstate
case "${1:-}" in
  start)
    truncate -s 32M "$img"; mkfs.ext4 -q -F "$img"; mkdir -p "$m"; mount -o loop "$img" "$m"
    fsfreeze --freeze "$m"
    setsid touch "$m/blocked" >/dev/null 2>&1 &
    sleep 1; echo "A touch process is now blocked" ;;
  stop)
    fsfreeze --unfreeze "$m" || true; sleep 1; umount "$m"; rmdir "$m"; rm -f "$img"; echo "Removed" ;;
  *) echo "Usage: $0 start|stop" >&2; exit 1 ;;
esac
