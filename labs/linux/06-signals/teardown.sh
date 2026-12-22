#!/usr/bin/env bash
sudo systemctl kill -s KILL lab-worker 2>/dev/null
sudo systemctl stop lab-worker 2>/dev/null
sudo rm -rf /opt/lab-worker /etc/systemd/system/lab-worker.service /run/lab-worker.state
sudo systemctl daemon-reload
pkill -KILL -u "$USER" -f lab-signals/ 2>/dev/null
rm -rf "$HOME/lab-signals"
echo "Removed the lab worker"
