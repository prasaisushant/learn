#!/usr/bin/env bash
# Three small changes.
. "$(dirname "$0")/../lib.sh"
# red: the entry for the other data centre is gone
bridge -n r1 fdb del 00:00:00:00:00:00 dev vxlan100 dst 198.51.100.1
bridge -n r1 fdb flush dev vxlan100 2>/dev/null
bridge -n r2 fdb del 00:00:00:00:00:00 dev vxlan100 dst 192.0.2.1
bridge -n r2 fdb flush dev vxlan100 2>/dev/null
ip -n red1 neigh flush dev eth0; ip -n red2 neigh flush dev eth0
# blue: another VNI on one side
ip -n r2 link del vxlan200
ip -n r2 link add vxlan200 type vxlan id 201 local 198.51.100.1 dstport 4789
ip -n r2 link set vxlan200 master br-blue up
bridge -n r2 fdb append 00:00:00:00:00:00 dev vxlan200 dst 192.0.2.1
ip -n blue1 neigh flush dev eth0; ip -n blue2 neigh flush dev eth0
# GRE: the provider "secured" its network
ip netns exec core nft 'table ip f { chain forward_all { type filter hook forward priority 0; ip protocol { tcp, udp, icmp } accept; drop; }; }'
echo "Something is broken now:"
echo "1. on red1 ping -c 2 172.16.0.2"
echo "2. on blue1 ping -c 2 172.16.0.2"
echo "3. on a1 ping -c 2 10.2.0.10   (while 'on r1 ping -c 2 198.51.100.1' works)"
