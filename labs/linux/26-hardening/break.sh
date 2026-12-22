#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
id lab-mia >/dev/null 2>&1 || { echo "Run setup.sh first" >&2; exit 1; }
# Every account here has a locked password, so nobody can log in with it.
id lab-support >/dev/null 2>&1 || useradd -o -u 0 -M -d /root -s /bin/bash lab-support
echo 'lab-mia ALL=(ALL) NOPASSWD: /usr/bin/vim' > /etc/sudoers.d/lab-tools
chmod 440 /etc/sudoers.d/lab-tools
install -m 4755 "$(readlink -f /usr/bin/bash)" /usr/local/bin/lab-helper
cat > /usr/local/bin/lab-rotate <<'EOF'
#!/bin/sh
date > /var/tmp/lab-rotate.last
EOF
chmod 777 /usr/local/bin/lab-rotate
echo '*/5 * * * * root /usr/local/bin/lab-rotate' > /etc/cron.d/lab-rotate
echo "Broken. Find four ways to become root on this machine."
