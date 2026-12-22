#!/usr/bin/env bash
# Installs lab-app (writes a log file and the journal) and a cleanup timer.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
install -d /opt/lab-app /var/log/lab-app
cat > /opt/lab-app/app.py <<'EOF'
import signal, sys, time
path = "/var/log/lab-app/app.log"
log = open(path, "a", buffering=1)
def reopen(signum, frame):
    global log
    log.close()
    log = open(path, "a", buffering=1)
signal.signal(signal.SIGHUP, reopen)
n = 0
while True:
    n += 1
    log.write(f"request {n} ok\n")
    if n % 10 == 0:
        print(f"<4>slow request {n}", flush=True)
    time.sleep(0.2)
EOF
cat > /etc/systemd/system/lab-app.service <<'EOF'
[Unit]
Description=Lab application with a log file
[Service]
ExecStart=/usr/bin/python3 /opt/lab-app/app.py
ExecReload=/bin/kill -HUP $MAINPID
EOF
cat > /etc/logrotate.d/lab-app <<'EOF'
/var/log/lab-app/app.log {
    size 1k
    rotate 3
    missingok
    notifempty
    create 0640 root adm
    postrotate
        systemctl reload lab-app
    endscript
}
EOF
cat > /etc/systemd/system/lab-tidy.service <<'EOF'
[Unit]
Description=Lab tidy job
[Service]
Type=oneshot
ExecStart=/usr/bin/logger -t lab-tidy "tidy finished"
EOF
cat > /etc/systemd/system/lab-tidy.timer <<'EOF'
[Unit]
Description=Run the lab tidy job every minute
[Timer]
OnCalendar=minutely
AccuracySec=1s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl start lab-app
systemctl enable --now --quiet lab-tidy.timer
echo "lab-app and lab-tidy.timer are running"
