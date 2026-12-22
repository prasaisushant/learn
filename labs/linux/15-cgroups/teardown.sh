#!/usr/bin/env bash
sudo systemctl stop lab-api lab-mem lab-cpu 2>/dev/null
sudo rm -rf /opt/lab-cg /etc/systemd/system/lab-api.service /etc/systemd/system/lab-batch.slice
sudo systemctl daemon-reload
sudo systemctl reset-failed 2>/dev/null
echo "Removed the lab services"
