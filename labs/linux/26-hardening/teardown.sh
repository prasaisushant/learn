#!/usr/bin/env bash
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
rm -f /etc/sudoers.d/lab-tools /usr/local/bin/lab-helper /usr/local/bin/lab-rotate \
  /etc/cron.d/lab-rotate /var/tmp/lab-rotate.last /etc/audit/rules.d/50-lab.rules
sed -i '/^lab-support:/d' /etc/passwd /etc/shadow
sed -i '/^lab-support:/d' /etc/group /etc/gshadow
userdel -r lab-mia 2>/dev/null || true
augenrules --load >/dev/null 2>&1 || true
echo "Removed the hardening lab"
