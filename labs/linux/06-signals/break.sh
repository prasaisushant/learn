#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
install -d /opt/lab-worker
cat > /opt/lab-worker/app.py <<'EOF'
import signal, sys, time
def stop(signum, frame):
    print("saving state", flush=True)
    open("/run/lab-worker.state", "w").write("saved\n")
    sys.exit(0)
signal.signal(signal.SIGTERM, stop)
print("app ready", flush=True)
while True:
    time.sleep(1)
EOF
cat > /opt/lab-worker/start.sh <<'EOF'
#!/bin/bash
export APP_ENV=production
python3 /opt/lab-worker/app.py
echo "app finished"
EOF
chmod +x /opt/lab-worker/start.sh
cat > /etc/systemd/system/lab-worker.service <<'EOF'
[Unit]
Description=Lab worker
[Service]
ExecStart=/opt/lab-worker/start.sh
KillMode=mixed
TimeoutStopSec=20
EOF
rm -f /run/lab-worker.state
systemctl daemon-reload
systemctl start lab-worker
echo "Broken. Stop the service: /run/lab-worker.state should then say \"saved\", but it is missing."
