#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
ip -n pc1 route del default
ip -n sw1 link set port2 down
systemctl stop 'netlab-web-server-80'
web server 8080
echo "Broken. pc1 cannot reach pc2, and nobody can open the web page."
