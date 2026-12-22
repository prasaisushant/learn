#!/usr/bin/env bash
sudo systemctl stop 'lab-load-*' lab-cache-warm lab-poll 2>/dev/null
sudo rm -f /var/tmp/lab-load /var/tmp/lab-cache /usr/local/bin/lab-cache-warm /usr/local/bin/lab-poll
echo "Stopped the lab load"
