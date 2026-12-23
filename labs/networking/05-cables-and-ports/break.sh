#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
tc -n pc1 qdisc add dev eth0 root netem corrupt 15%
ip -n pc2 link set eth0 mtu 1400
echo "Broken. The connection between pc1 and pc2 is slow, and some requests hang."
