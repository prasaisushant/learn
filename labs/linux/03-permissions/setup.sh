#!/usr/bin/env bash
# Creates users alice and bob, the group dev, and a shared directory.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v setfacl >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq -o DPkg::Lock::Timeout=300 acl >/dev/null
groupadd -f dev
for u in alice bob; do id "$u" >/dev/null 2>&1 || useradd -m -s /bin/bash "$u"; done
usermod -aG dev alice
mkdir -p /srv/lab-app
printf 'port=8080\n' > /srv/lab-app/config.yml
chown -R root:dev /srv/lab-app
chmod 750 /srv/lab-app
chmod 640 /srv/lab-app/config.yml
echo "Users alice (in dev) and bob (not in dev) are ready"
