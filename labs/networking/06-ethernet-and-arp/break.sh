#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
addr pc3 eth0 10.6.0.2/24
ip -n pc1 neigh replace 10.6.0.3 lladdr 02:00:00:00:00:99 dev eth0 nud permanent
ip netns exec pc3 arping -q -c 1 -U -I eth0 10.6.0.2 || true
echo "Broken. The web page of 10.6.0.2 opens only sometimes or not at all, and pc1 cannot reach pc3."
