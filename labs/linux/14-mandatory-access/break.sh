#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
mkdir -p /data/reports
echo "annual numbers" > /data/reports/annual.txt
chmod -R 755 /data/reports
sed -i 's#/var/log/lab-report.log#/var/log/lab/report.log#' /usr/local/bin/lab-report
mkdir -p /var/log/lab
echo "Broken. 'sudo lab-report /data/reports/annual.txt' is refused, although root owns everything."
