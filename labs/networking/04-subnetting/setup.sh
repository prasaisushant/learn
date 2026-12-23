#!/usr/bin/env bash
# One router with four subnets, cut from 10.20.0.0/24.
#   office  10.20.0.0/25    wifi 10.20.0.128/26    servers 10.20.0.192/28    link 10.20.0.208/30
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node office wifi server
router r1 r2
cable office eth0 r1 office
cable wifi eth0 r1 wifi
cable server eth0 r2 servers
cable r1 tor2 r2 tor1
addr office eth0 10.20.0.10/25
addr r1 office 10.20.0.1/25
addr wifi eth0 10.20.0.140/26
addr r1 wifi 10.20.0.129/26
addr server eth0 10.20.0.200/28
addr r2 servers 10.20.0.193/28
addr r1 tor2 10.20.0.209/30
addr r2 tor1 10.20.0.210/30
gateway office 10.20.0.1
gateway wifi 10.20.0.129
gateway server 10.20.0.193
ip -n r1 route add 10.20.0.192/28 via 10.20.0.210
ip -n r2 route add 10.20.0.0/24 via 10.20.0.209
web server
echo "Ready. Try: sudo ip netns exec office curl http://10.20.0.200/"
