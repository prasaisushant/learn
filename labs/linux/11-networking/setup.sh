#!/usr/bin/env bash
# Builds three network namespaces: client -- router -- server.
#   client 10.10.1.2/24 -- 10.10.1.1 router 10.10.2.1 -- 10.10.2.2/24 server
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
for n in client router server; do ip netns add $n; ip -n $n link set lo up; done
ip link add c0 netns client type veth peer name r1 netns router
ip link add s0 netns server type veth peer name r2 netns router
ip -n client addr add 10.10.1.2/24 dev c0
ip -n router addr add 10.10.1.1/24 dev r1
ip -n router addr add 10.10.2.1/24 dev r2
ip -n server addr add 10.10.2.2/24 dev s0
ip -n client link set c0 up; ip -n router link set r1 up
ip -n router link set r2 up; ip -n server link set s0 up
ip -n client route add default via 10.10.1.1
ip -n server route add default via 10.10.2.1
ip netns exec router sysctl -qw net.ipv4.ip_forward=1
mkdir -p /srv/lab-net && echo "hello from server" > /srv/lab-net/index.html
systemd-run --quiet --unit=lab-net-web --collect ip netns exec server \
  python3 -m http.server 80 --directory /srv/lab-net
echo "Ready. Try: sudo ip netns exec client ping -c 2 10.10.2.2"
