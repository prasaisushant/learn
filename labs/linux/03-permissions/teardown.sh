#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
rm -rf /srv/lab-app /srv/lab-shared
for u in alice bob; do userdel -r "$u" 2>/dev/null; done
groupdel dev 2>/dev/null
echo "Removed the lab users, group and files"
