#!/usr/bin/env bash
# Two switches with VLAN 10 (staff) and VLAN 20 (guests), a trunk between them, and a router on a stick.
#   staff1, guest1 -- sw1 == trunk == sw2 -- staff2, guest2
#                      |
#                     r1 (eth0.10, eth0.20)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node staff1 guest1 staff2 guest2
switch sw1 sw2
router r1
cable staff1 eth0 sw1 port1
cable guest1 eth0 sw1 port2
cable r1 eth0 sw1 port3
cable sw1 trunk sw2 trunk
cable staff2 eth0 sw2 port1
cable guest2 eth0 sw2 port2
for s in sw1 sw2; do
  ip -n $s link set br0 type bridge vlan_filtering 1 vlan_default_pvid 0
  bridge -n $s vlan add vid 10 dev port1 pvid untagged
  bridge -n $s vlan add vid 20 dev port2 pvid untagged
  bridge -n $s vlan add vid 10 dev trunk
  bridge -n $s vlan add vid 20 dev trunk
done
bridge -n sw1 vlan add vid 10 dev port3
bridge -n sw1 vlan add vid 20 dev port3
ip -n r1 link add link eth0 name eth0.10 type vlan id 10
ip -n r1 link add link eth0 name eth0.20 type vlan id 20
ip -n r1 link set eth0.10 up
ip -n r1 link set eth0.20 up
addr r1 eth0.10 10.0.10.1/24
addr r1 eth0.20 10.0.20.1/24
addr staff1 eth0 10.0.10.11/24
addr staff2 eth0 10.0.10.12/24
addr guest1 eth0 10.0.20.11/24
addr guest2 eth0 10.0.20.12/24
gateway staff1 10.0.10.1
gateway staff2 10.0.10.1
gateway guest1 10.0.20.1
gateway guest2 10.0.20.1
echo "Ready. Try: sudo bridge -n sw1 vlan show"
