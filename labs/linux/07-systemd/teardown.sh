#!/usr/bin/env bash
sudo systemctl disable --now lab-web lab-prepare 2>/dev/null
sudo rm -rf /etc/systemd/system/lab-web.service /etc/systemd/system/lab-web.service.d /etc/systemd/system/lab-prepare.service /etc/lab-web.env /srv/lab-web
sudo systemctl daemon-reload
sudo systemctl reset-failed 2>/dev/null
echo "Removed the lab services"
