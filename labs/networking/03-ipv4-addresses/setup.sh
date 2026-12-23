#!/usr/bin/env bash
# An office with two computers and a printer, a router, and a server in a second network.
#   pc1 192.168.50.10, pc2 .20, printer .200 -- sw1 -- 192.168.50.1 r1 192.168.60.1 -- 192.168.60.10 server
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node pc1 pc2 printer server
switch sw1
router r1
cable pc1 eth0 sw1 port1
cable pc2 eth0 sw1 port2
cable printer eth0 sw1 port3
cable r1 lan sw1 port4
cable r1 servers server eth0
addr pc1 eth0 192.168.50.10/24
addr pc2 eth0 192.168.50.20/24
addr printer eth0 192.168.50.200/24
addr r1 lan 192.168.50.1/24
addr r1 servers 192.168.60.1/24
addr server eth0 192.168.60.10/24
for n in pc1 pc2 printer; do gateway $n 192.168.50.1; done
gateway server 192.168.60.1
web printer
web server
echo "Ready. Try: sudo ip netns exec pc1 curl http://192.168.50.200/"
