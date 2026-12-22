#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
[ -e /etc/apparmor.d/lab-report ] && apparmor_parser -R /etc/apparmor.d/lab-report
rm -rf /etc/apparmor.d/lab-report /etc/apparmor.d/disable/lab-report /usr/local/bin/lab-report /srv/lab-report /data/reports /var/log/lab-report.log /var/log/lab
rmdir /data 2>/dev/null
echo "Removed the lab script and profile"
