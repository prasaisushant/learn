#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
sed -i 's/^wpa_passphrase=.*/wpa_passphrase=another-long-password/' "$RUN/hostapd.conf"
sed -i 's/^channel=.*/channel=3/' "$RUN/hostapd.conf"
systemctl stop netlab-hostapd
sleep 1
service ap hostapd hostapd "$RUN/hostapd.conf"
echo "Broken. The laptop cannot join the network lab-wifi any more."
