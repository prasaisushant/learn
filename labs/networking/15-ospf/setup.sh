#!/usr/bin/env bash
# Four routers with OSPF, all in area 0.
#                 r2
#          10   /    \   10
#   pc -- r1 --        -- r4 -- server
#         100   \    /   100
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
addr server eth0 10.2.0.10/24
gateway pc 10.1.0.1
gateway server 10.2.0.1
port() { echo "interface $1"; echo " ip address $2"; echo " ip ospf area 0"; shift 2; for l in "$@"; do echo " $l"; done; echo exit; }
lan() { echo "interface lan"; echo " ip address $1"; echo " ip ospf area 0"; echo " ip ospf passive"; echo exit; }
ospf() { echo "interface lo"; echo " ip address $1/32"; echo " ip ospf area 0"; echo exit; echo "router ospf"; echo " ospf router-id $1"; echo exit; }
P="ip ospf network point-to-point"
{ echo "hostname r1"; port to-r2 10.0.12.1/30 "ip ospf cost 10" "$P"; port to-r3 10.0.13.1/30 "ip ospf cost 100" "$P"; lan 10.1.0.1/24; ospf 1.1.1.1; } | frr r1 ospfd &
{ echo "hostname r2"; port to-r1 10.0.12.2/30 "ip ospf cost 10" "$P"; port to-r4 10.0.24.1/30 "ip ospf cost 10" "$P"; ospf 2.2.2.2; } | frr r2 ospfd &
{ echo "hostname r3"; port to-r1 10.0.13.2/30 "ip ospf cost 100" "$P"; port to-r4 10.0.34.1/30 "ip ospf cost 100" "$P"; ospf 3.3.3.3; } | frr r3 ospfd &
{ echo "hostname r4"; port to-r2 10.0.24.2/30 "ip ospf cost 10" "$P"; port to-r3 10.0.34.2/30 "ip ospf cost 100" "$P"; lan 10.2.0.1/24; ospf 4.4.4.4; } | frr r4 ospfd &
wait
web server
echo "Ready. Wait 15 seconds. Then try: sudo ./cli r1 -c 'show ip ospf neighbor'"
