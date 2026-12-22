#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
install -d /opt/lab-collector
cat > /opt/lab-collector/collector.py <<'EOF'
import os, time
n = 0
while True:
    if n < 300:
        if os.fork() == 0:
            os._exit(0)
        n += 1
    time.sleep(0.01)
EOF
systemd-run --quiet --unit=lab-collector --collect -p TasksMax=310 python3 /opt/lab-collector/collector.py
systemd-run --quiet --unit=lab-indexer --collect -p Nice=-5 bash -c 'exec -a "[kworker/u9:3]" python3 -c "
while True: pass"'
sleep 5
echo "Broken. The server feels slow, and monitoring reports hundreds of dead processes."
