#!/usr/bin/env bash
# Runs a second SSH server on port 2200, so the lab cannot lock you out,
# and creates the user deploy with a key for you.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
me="${SUDO_USER:-root}"; home=$(getent passwd "$me" | cut -d: -f6)
id deploy >/dev/null 2>&1 || useradd -m -s /bin/bash deploy
usermod -p '*' deploy
[ -e "$home/.ssh/lab_ed25519" ] || sudo -u "$me" sh -c "mkdir -p -m 700 '$home/.ssh' && ssh-keygen -q -t ed25519 -N '' -C lab -f '$home/.ssh/lab_ed25519'"
install -d -o deploy -g deploy -m 700 /home/deploy/.ssh
install -o deploy -g deploy -m 600 "$home/.ssh/lab_ed25519.pub" /home/deploy/.ssh/authorized_keys
cat > /etc/ssh/lab_sshd_config <<'EOF'
Port 2200
ListenAddress 127.0.0.1
HostKey /etc/ssh/ssh_host_ed25519_key
PidFile /run/lab-sshd.pid
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
UsePAM yes
LogLevel VERBOSE
Subsystem sftp internal-sftp
EOF
mkdir -p /run/sshd
/usr/sbin/sshd -t -f /etc/ssh/lab_sshd_config
systemctl stop lab-sshd 2>/dev/null || true
systemd-run --quiet --unit=lab-sshd --collect -p RuntimeDirectory=sshd -p RuntimeDirectoryPreserve=yes /usr/sbin/sshd -D -f /etc/ssh/lab_sshd_config
echo "Ready. Try: ssh -i ~/.ssh/lab_ed25519 -p 2200 deploy@127.0.0.1"
