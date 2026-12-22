#!/usr/bin/env bash
# Creates a normal user and an audit rule for the hardening lab.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v auditctl >/dev/null || { echo "Install first: sudo apt install auditd" >&2; exit 1; }
id lab-mia >/dev/null 2>&1 || useradd -m -s /bin/bash lab-mia
cat > /etc/audit/rules.d/50-lab.rules <<'EOF'
-a always,exit -F arch=b64 -F path=/etc/passwd -F perm=wa -F key=lab-accounts
-a always,exit -F arch=b64 -F dir=/etc/sudoers.d -F perm=wa -F key=lab-sudo
EOF
augenrules --load >/dev/null 2>&1
echo "Ready: user lab-mia, and audit rules lab-accounts and lab-sudo"
