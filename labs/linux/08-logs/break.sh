#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
sed -i '/postrotate/,/endscript/d' /etc/logrotate.d/lab-app
systemctl restart lab-app
sleep 20
logrotate -f /etc/logrotate.d/lab-app
systemctl stop lab-tidy.timer
sed -i 's/^OnCalendar=.*/OnCalendar=*-02-30 00:00:00/' /etc/systemd/system/lab-tidy.timer
systemctl daemon-reload
systemctl start lab-tidy.timer
sleep 2
echo "Broken. app.log stays empty although lab-app is running, and lab-tidy no longer runs."
