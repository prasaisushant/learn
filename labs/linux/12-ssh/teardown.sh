#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
home=$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)
systemctl stop lab-sshd 2>/dev/null
rm -f /etc/ssh/lab_sshd_config "$home/.ssh/lab_ed25519" "$home/.ssh/lab_ed25519.pub"
userdel -r deploy 2>/dev/null
echo "Removed the lab SSH server, key and user"
