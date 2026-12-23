#!/usr/bin/env bash
# Two computers, a switch, a router and a web server.
#   pc1 192.168.1.11 --+
#                      +-- sw1 -- 192.168.1.1 r1 203.0.113.1 -- 203.0.113.10 server
#   pc2 192.168.1.12 --+
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node pc1 pc2 server
switch sw1
router r1
cable pc1 eth0 sw1 port1
cable pc2 eth0 sw1 port2
cable r1 lan sw1 port3
cable r1 wan server eth0
addr pc1 eth0 192.168.1.11/24
addr pc2 eth0 192.168.1.12/24
addr r1 lan 192.168.1.1/24
addr r1 wan 203.0.113.1/24
addr server eth0 203.0.113.10/24
gateway pc1 192.168.1.1
gateway pc2 192.168.1.1
gateway server 203.0.113.1
web server
echo "Ready. Try: sudo ip netns exec pc1 ping -c 2 192.168.1.12"
