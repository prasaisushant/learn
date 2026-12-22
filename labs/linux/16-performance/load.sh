#!/usr/bin/env bash
# Usage: sudo ./load.sh cpu|disk|memory|stop
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
case "${1:-}" in
  cpu)
    for i in $(seq $(( $(nproc) * 2 ))); do
      systemd-run --quiet --unit=lab-load-cpu$i --collect python3 -c 'while True: pass'
    done ;;
  disk)
    systemd-run --quiet --unit=lab-load-disk --collect bash -c \
      'while :; do dd if=/dev/zero of=/var/tmp/lab-load bs=1M count=200 oflag=direct status=none; done' ;;
  memory)
    systemd-run --quiet --unit=lab-load-memory --collect -p MemoryHigh=100M -p MemoryMax=400M -p MemorySwapMax=0 \
      python3 -c 'import time
d = [bytearray(b"x" * 1048576) for _ in range(130)]
time.sleep(86400)' ;;
  stop)
    systemctl stop 'lab-load-*' 2>/dev/null || true
    rm -f /var/tmp/lab-load ;;
  *) echo "Usage: $0 cpu|disk|memory|stop" >&2; exit 1 ;;
esac
echo "done: $1"
