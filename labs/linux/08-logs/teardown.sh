#!/usr/bin/env bash
sudo systemctl disable --now lab-tidy.timer lab-app 2>/dev/null
sudo rm -rf /opt/lab-app /var/log/lab-app /etc/logrotate.d/lab-app /etc/systemd/system/lab-app.service /etc/systemd/system/lab-tidy.service /etc/systemd/system/lab-tidy.timer
sudo systemctl daemon-reload
echo "Removed the lab application and timer"
