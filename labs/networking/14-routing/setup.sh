#!/usr/bin/env bash
# Four routers with two ways between pc and server. All routes are static.
#                 r2
#               /    \
#   pc -- r1 --        -- r4 -- server
#               \    /
#                 r3
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node pc server
router r1 r2 r3 r4
cable pc eth0 r1 lan
cable r1 to-r2 r2 to-r1
cable r1 to-r3 r3 to-r1
cable r2 to-r4 r4 to-r2
cable r3 to-r4 r4 to-r3
cable r4 lan server eth0
addr pc eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 to-r2 10.0.12.1/30
addr r2 to-r1 10.0.12.2/30
addr r1 to-r3 10.0.13.1/30
addr r3 to-r1 10.0.13.2/30
addr r2 to-r4 10.0.24.1/30
addr r4 to-r2 10.0.24.2/30
addr r3 to-r4 10.0.34.1/30
addr r4 to-r3 10.0.34.2/30
addr r4 lan 10.2.0.1/24
addr server eth0 10.2.0.10/24
gateway pc 10.1.0.1
gateway server 10.2.0.1
ip -n r1 route add 10.2.0.0/24 via 10.0.12.2 metric 10
ip -n r1 route add 10.2.0.0/24 via 10.0.13.2 metric 200
ip -n r2 route add 10.2.0.0/24 via 10.0.24.2
ip -n r2 route add 10.1.0.0/24 via 10.0.12.1
ip -n r3 route add 10.2.0.0/24 via 10.0.34.2
ip -n r3 route add 10.1.0.0/24 via 10.0.13.1
ip -n r4 route add 10.1.0.0/24 via 10.0.24.1 metric 10
ip -n r4 route add 10.1.0.0/24 via 10.0.34.1 metric 200
ip -n r1 route add 10.0.24.0/30 via 10.0.12.2
ip -n r1 route add 10.0.34.0/30 via 10.0.13.2
ip -n r4 route add 10.0.12.0/30 via 10.0.24.1
ip -n r4 route add 10.0.13.0/30 via 10.0.34.1
web server
echo "Ready. Try: on pc traceroute -n 10.2.0.10"
