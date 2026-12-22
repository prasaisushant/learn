#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ ! -x /usr/local/sbin/lab-box ] || lab-box stop
rm -rf /var/lib/lab-box /usr/local/sbin/lab-box
echo "Removed the container lab"
