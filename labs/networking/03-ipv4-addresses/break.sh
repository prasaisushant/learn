#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
ip -n pc1 addr flush dev eth0
addr pc1 eth0 192.168.50.10/16
gateway pc1 192.168.50.1
ip -n pc2 route replace default via 192.168.50.2
ip -n printer addr flush dev eth0
addr printer eth0 192.168.51.200/24
echo "Broken. pc1 and pc2 cannot open the server, and nobody can print."
