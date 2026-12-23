#!/usr/bin/env bash
# Three switches in a ring with the spanning tree protocol, and a server with two cables in one bundle.
#        sw1
#       /   \
#     sw2 -- sw3 == server (bond0)
#      |
#     pc
# With STP=0 in front of the command, the switches do not use the spanning tree protocol.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
switch sw1 sw2 sw3
node pc server
for s in sw1 sw2 sw3; do
  ip -n $s link set br0 type bridge stp_state "${STP:-1}" forward_delay 400 hello_time 100 max_age 600
done
ip -n sw1 link set br0 type bridge priority 4096
ip -n sw2 link set br0 type bridge priority 8192
cable sw1 to-sw2 sw2 to-sw1
cable sw1 to-sw3 sw3 to-sw1
cable sw2 to-sw3 sw3 to-sw2
cable pc eth0 sw2 port1
addr pc eth0 10.12.0.10/24
for n in server sw3; do
  ip -n $n link add bond0 type bond mode 802.3ad miimon 100 lacp_rate fast xmit_hash_policy layer3+4
done
for i in 1 2; do
  ip link add eth$i netns server type veth peer name lag$i netns sw3
  ip -n server link set eth$i master bond0
  ip -n sw3 link set lag$i master bond0
done
ip -n server link set bond0 up
ip -n sw3 link set bond0 master br0
ip -n sw3 link set bond0 up
addr server bond0 10.12.0.20/24
echo "Ready. Wait 10 seconds for the spanning tree. Then try: sudo bridge -n sw3 link show"
