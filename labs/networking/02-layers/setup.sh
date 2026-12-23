#!/usr/bin/env bash
# A client, two routers and a server, to watch the headers change on the way.
#   client 10.1.0.2 -- 10.1.0.1 r1 10.9.0.1 -- 10.9.0.2 r2 10.2.0.1 -- 10.2.0.2 server
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node client server
router r1 r2
cable client eth0 r1 left
cable r1 right r2 left
cable r2 right server eth0
addr client eth0 10.1.0.2/24
addr r1 left 10.1.0.1/24
addr r1 right 10.9.0.1/24
addr r2 left 10.9.0.2/24
addr r2 right 10.2.0.1/24
addr server eth0 10.2.0.2/24
gateway client 10.1.0.1
gateway server 10.2.0.1
ip -n r1 route add 10.2.0.0/24 via 10.9.0.2
ip -n r2 route add 10.1.0.0/24 via 10.9.0.1
web server
echo "Ready. Try: sudo ip netns exec client curl http://10.2.0.2/"
