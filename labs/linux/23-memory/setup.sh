#!/usr/bin/env bash
# Installs a small program that reserves and uses memory. Needs root and python3.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
mkdir -p /opt/lab-mem
cat > /opt/lab-mem/hold.py <<'EOF'
import mmap, sys, time
reserve, use = int(sys.argv[1]), int(sys.argv[2])
area = mmap.mmap(-1, reserve << 20, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
for page in range(0, use << 20, 4096):
    area[page] = 1
print(f"reserved {reserve} MB, used {use} MB", flush=True)
time.sleep(86400)
EOF
echo "Ready. Example: python3 /opt/lab-mem/hold.py 200 100"
