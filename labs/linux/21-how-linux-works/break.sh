#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -d /opt/lab-greet ] || { echo "Run setup.sh first" >&2; exit 1; }
rm -f /etc/ld.so.conf.d/lab-greet.conf /etc/lab-greet.conf
ldconfig
mkfifo -m 644 /etc/lab-greet.conf
echo "Broken. Run: lab-greet"
