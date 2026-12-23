#!/usr/bin/env bash
# Three computers on one switch.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need arping arping
node pc1 pc2 pc3
switch sw1
cable pc1 eth0 sw1 port1
cable pc2 eth0 sw1 port2
cable pc3 eth0 sw1 port3
addr pc1 eth0 10.6.0.1/24
addr pc2 eth0 10.6.0.2/24
addr pc3 eth0 10.6.0.3/24
web pc2
echo "Ready. Try: sudo ip netns exec pc1 ping -c 1 10.6.0.2"
