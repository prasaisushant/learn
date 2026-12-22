#!/usr/bin/env bash
set -uo pipefail
sudo systemctl stop lab-collector lab-indexer 2>/dev/null
sudo rm -rf /opt/lab-collector
pkill -u "$USER" -f lab-proc/ 2>/dev/null
rm -rf "$HOME/lab-proc"
echo "Removed the lab processes and files"
