#!/usr/bin/env bash
# A company (AS 65001) with two providers.
#   pc -- r1 (AS 65001) -- isp1 (AS 65010) --\
#           \                                 web (AS 65030) -- server
#            ------------ isp2 (AS 65020) --/
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node pc server
router r1 isp1 isp2 web
cable pc eth0 r1 lan
cable r1 to-isp1 isp1 to-r1
cable r1 to-isp2 isp2 to-r1
cable isp1 to-web web to-isp1
cable isp2 to-web web to-isp2
cable web lan server eth0
addr pc eth0 198.51.100.10/24
addr server eth0 203.0.113.10/24
gateway pc 198.51.100.1
gateway server 203.0.113.1
port() { echo "interface $1"; echo " ip address $2"; echo exit; }
peer() { echo " neighbor $1 remote-as $2"; echo " neighbor $1 description $3"; echo " neighbor $1 timers 3 9"; echo " neighbor $1 timers connect 5"; }
start() { echo "router bgp $1"; echo " bgp router-id $2"; echo " no bgp ebgp-requires-policy"; echo " no bgp default ipv4-unicast"; }
family() { echo " address-family ipv4 unicast"; for l in "$@"; do echo "  $l"; done; echo " exit-address-family"; echo exit; }
{ echo "hostname r1"; port lan 198.51.100.1/24; port to-isp1 10.0.10.1/30; port to-isp2 10.0.20.1/30
  echo "ip prefix-list OURS permit 198.51.100.0/24"
  start 65001 1.1.1.1; peer 10.0.10.2 65010 isp1; peer 10.0.20.2 65020 isp2
  family "network 198.51.100.0/24" "neighbor 10.0.10.2 activate" "neighbor 10.0.10.2 prefix-list OURS out" \
    "neighbor 10.0.10.2 soft-reconfiguration inbound" "neighbor 10.0.20.2 activate" "neighbor 10.0.20.2 prefix-list OURS out" \
    "neighbor 10.0.20.2 soft-reconfiguration inbound"; } | frr r1 bgpd &
{ echo "hostname isp1"; port to-r1 10.0.10.2/30; port to-web 10.0.13.1/30
  start 65010 10.10.10.10; peer 10.0.10.1 65001 company; peer 10.0.13.2 65030 web
  family "neighbor 10.0.10.1 activate" "neighbor 10.0.13.2 activate"; } | frr isp1 bgpd &
{ echo "hostname isp2"; port to-r1 10.0.20.2/30; port to-web 10.0.23.1/30
  start 65020 20.20.20.20; peer 10.0.20.1 65001 company; peer 10.0.23.2 65030 web
  family "neighbor 10.0.20.1 activate" "neighbor 10.0.23.2 activate"; } | frr isp2 bgpd &
{ echo "hostname web"; port lan 203.0.113.1/24; port to-isp1 10.0.13.2/30; port to-isp2 10.0.23.2/30
  start 65030 30.30.30.30; peer 10.0.13.1 65010 isp1; peer 10.0.23.1 65020 isp2
  family "network 203.0.113.0/24" "neighbor 10.0.13.1 activate" "neighbor 10.0.23.1 activate"; } | frr web bgpd &
wait
web server
echo "Ready. Wait 15 seconds. Then try: sudo ./cli r1 -c 'show bgp summary'"
