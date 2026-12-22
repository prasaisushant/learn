#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
mkdir -p /srv/lab-app/releases/v2
printf 'version=2\n' > /srv/lab-app/releases/v2/app.conf
chown -R root:dev /srv/lab-app/releases
chmod 2750 /srv/lab-app/releases/v2
chmod 640 /srv/lab-app/releases/v2/app.conf
chmod 740 /srv/lab-app/releases
setfacl -m u:bob:r /srv/lab-app/releases/v2/app.conf
setfacl -m m::--- /srv/lab-app/releases/v2/app.conf
echo "Broken. alice cannot read /srv/lab-app/releases/v2/app.conf"
