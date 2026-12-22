#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
apt-mark unhold hello-lab >/dev/null 2>&1
apt-get purge -y -qq hello-lab >/dev/null 2>&1
rm -rf /srv/lab-repo /etc/apt/sources.list.d/lab.sources /etc/apt/sources.list.d/tools.sources /etc/apt/preferences.d/99-lab
apt-get update -qq
echo "Removed the lab package and repositories"
