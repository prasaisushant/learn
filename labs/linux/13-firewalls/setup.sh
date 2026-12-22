#!/usr/bin/env bash
# Two namespaces joined by a cable: client 10.20.0.2 and server 10.20.0.1.
# The server runs web services on ports 80 and 8080. Your own firewall is not touched.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
for n in client server; do ip netns add $n; ip -n $n link set lo up; done
ip link add c0 netns client type veth peer name s0 netns server
ip -n client addr add 10.20.0.2/24 dev c0; ip -n client link set c0 up
ip -n server addr add 10.20.0.1/24 dev s0; ip -n server link set s0 up
mkdir -p /srv/lab-fw && echo "hello through the firewall" > /srv/lab-fw/index.html
for p in 80 8080; do
  systemd-run --quiet --unit=lab-fw-$p --collect ip netns exec server \
    python3 -m http.server $p --directory /srv/lab-fw
done
echo "Ready. Try: sudo ip netns exec client curl http://10.20.0.1/"
