#!/usr/bin/env bash
# A slow line (10 Mbit/s) that phone calls and a backup share. And a multicast sender.
#   phone 10.1.0.10, backup 10.1.0.20 -- sw1 -- lan r1 wan --(10 Mbit/s)-- wan r2 lan -- sw2 -- server 10.2.0.10, tv1 10.2.0.21, tv2 10.2.0.22
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need iperf3 iperf3
need smcrouted smcroute
need socat socat
node phone backup server tv1 tv2
switch sw1 sw2
router r1 r2
cable phone eth0 sw1 port1
cable backup eth0 sw1 port2
cable r1 lan sw1 port3
cable r1 wan r2 wan
cable r2 lan sw2 port1
cable server eth0 sw2 port2
cable tv1 eth0 sw2 port3
cable tv2 eth0 sw2 port4
addr phone eth0 10.1.0.10/24
addr backup eth0 10.1.0.20/24
addr r1 lan 10.1.0.1/24
addr r1 wan 10.0.12.1/30
addr r2 wan 10.0.12.2/30
addr r2 lan 10.2.0.1/24
addr server eth0 10.2.0.10/24
addr tv1 eth0 10.2.0.21/24
addr tv2 eth0 10.2.0.22/24
gateway phone 10.1.0.1
gateway backup 10.1.0.1
gateway r1 10.0.12.2
gateway r2 10.0.12.1
for n in server tv1 tv2; do gateway $n 10.2.0.1; done
# The slow line: 10 Mbit/s with one big queue
ip netns exec r1 tc qdisc add dev wan root tbf rate 10mbit burst 15k limit 375k
# The phone marks its packets as voice
ip netns exec phone nft 'table ip marking { chain out { type filter hook output priority mangle; udp dport 5004 ip dscp set ef; icmp type echo-request ip dscp set ef; }; }'
service server iperf iperf3 -s
# Multicast: the switch sw2 listens to IGMP, the routers pass on what is asked for
ip -n sw2 link set br0 type bridge mcast_snooping 1 mcast_querier 1
echo "Ready. Try: on phone ping -c 5 10.2.0.10"
