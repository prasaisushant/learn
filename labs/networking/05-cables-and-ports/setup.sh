#!/usr/bin/env bash
# Two computers with one cable between them.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need ethtool ethtool
node pc1 pc2
cable pc1 eth0 pc2 eth0
addr pc1 eth0 10.5.0.1/24
addr pc2 eth0 10.5.0.2/24
web pc2
echo "Ready. Try: sudo ip netns exec pc1 ethtool eth0"
