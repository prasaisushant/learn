#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
rm -rf /opt/lab-greet
rm -f /usr/local/bin/lab-greet /etc/ld.so.conf.d/lab-greet.conf /etc/lab-greet.conf
ldconfig
echo "Removed lab-greet"
