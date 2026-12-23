#!/usr/bin/env bash
# Two data centres with a routed network between them.
#   a1 10.1.0.10 -- lan r1 192.0.2.1 -- core -- 198.51.100.1 r2 lan -- b1 10.2.0.10        (for GRE)
#   red1  172.16.0.1  -- r1 br0 ... VXLAN 100 ... r2 br0 -- red2  172.16.0.2     (one network over both)
#   blue1 172.16.0.1  -- r1 br1 ... VXLAN 200 ... r2 br1 -- blue2 172.16.0.2     (same addresses, separate)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node a1 b1 red1 red2 blue1 blue2
router r1 r2 core
cable a1 eth0 r1 lan
cable b1 eth0 r2 lan
cable r1 wan core c1
cable r2 wan core c2
cable red1 eth0 r1 red
cable red2 eth0 r2 red
cable blue1 eth0 r1 blue
cable blue2 eth0 r2 blue
addr a1 eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr b1 eth0 10.2.0.10/24
addr r2 lan 10.2.0.1/24
addr r1 wan 192.0.2.1/24
addr core c1 192.0.2.254/24
addr core c2 198.51.100.254/24
addr r2 wan 198.51.100.1/24
gateway a1 10.1.0.1
gateway b1 10.2.0.1
gateway r1 192.0.2.254
gateway r2 198.51.100.254
addr red1 eth0 172.16.0.1/24
addr red2 eth0 172.16.0.2/24
addr blue1 eth0 172.16.0.1/24
addr blue2 eth0 172.16.0.2/24

# GRE between r1 and r2
ip -n r1 link add gre1 type gre local 192.0.2.1 remote 198.51.100.1 ttl 64
ip -n r2 link add gre1 type gre local 198.51.100.1 remote 192.0.2.1 ttl 64
addr r1 gre1 10.255.0.1/30
addr r2 gre1 10.255.0.2/30
ip -n r1 link set gre1 up
ip -n r2 link set gre1 up
ip -n r1 route add 10.2.0.0/24 via 10.255.0.2
ip -n r2 route add 10.1.0.0/24 via 10.255.0.1

# VXLAN: one bridge and one number (VNI) for each customer
overlay() { # NODE BRIDGE PORT VNI LOCAL REMOTE
  ip -n "$1" link add "$2" type bridge
  ip -n "$1" link set "$2" up
  ip -n "$1" link set "$3" master "$2"
  ip -n "$1" link add "vxlan$4" type vxlan id "$4" local "$5" dstport 4789
  ip -n "$1" link set "vxlan$4" master "$2" up
  bridge -n "$1" fdb append 00:00:00:00:00:00 dev "vxlan$4" dst "$6"
}
overlay r1 br-red red 100 192.0.2.1 198.51.100.1
overlay r2 br-red red 100 198.51.100.1 192.0.2.1
overlay r1 br-blue blue 200 192.0.2.1 198.51.100.1
overlay r2 br-blue blue 200 198.51.100.1 192.0.2.1
ip -n red1 link set eth0 mtu 1450
ip -n red2 link set eth0 mtu 1450
ip -n blue1 link set eth0 mtu 1450
ip -n blue2 link set eth0 mtu 1450
web b1
web red2
web blue2
echo "Ready. Try: on a1 curl http://10.2.0.10/   and   on red1 curl http://172.16.0.2/"
