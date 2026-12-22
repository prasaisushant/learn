#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
chmod 775 /home/deploy
echo 'AllowUsers admin' >> /etc/ssh/lab_sshd_config
systemctl stop lab-sshd
systemd-run --quiet --unit=lab-sshd --collect -p RuntimeDirectory=sshd -p RuntimeDirectoryPreserve=yes /usr/sbin/sshd -D -f /etc/ssh/lab_sshd_config
echo "Broken. deploy can no longer log in on port 2200."
