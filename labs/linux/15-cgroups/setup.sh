#!/usr/bin/env bash
# Prepares two small programs in /opt/lab-cg.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
install -d /opt/lab-cg
cat > /opt/lab-cg/eat.py <<'EOF'
# Uses memory in 10 MB steps up to the given number of MB, then waits.
import sys, time
limit = int(sys.argv[1]); data = []
for mb in range(10, limit + 1, 10):
    data.append(bytearray(b"x" * 10 * 1024 * 1024))
    print(f"using {mb} MB", flush=True)
    time.sleep(0.1)
time.sleep(86400)
EOF
cat > /opt/lab-cg/spin.py <<'EOF'
while True:
    pass
EOF
echo "Ready in /opt/lab-cg"
