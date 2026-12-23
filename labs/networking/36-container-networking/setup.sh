#!/usr/bin/env bash
# Build by hand what Docker builds: a host with a bridge, two containers, NAT and a published port.
#   client 203.0.113.10 -- 203.0.113.50 host -- docker0-like bridge "cni0" 172.18.0.1 -- app .2, db .3
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node client app db
router host
cable client eth0 host eth0
addr client eth0 203.0.113.10/24
addr host eth0 203.0.113.50/24
gateway client 203.0.113.50
# 1. the bridge
ip -n host link add cni0 type bridge
addr host cni0 172.18.0.1/16
ip -n host link set cni0 up
# 2. one veth pair for each container
for c in app db; do
  ip link add eth0 netns "$c" type veth peer name "veth-$c" netns host
  ip -n host link set "veth-$c" master cni0 up
  ip -n "$c" link set eth0 up
done
addr app eth0 172.18.0.2/16
addr db eth0 172.18.0.3/16
gateway app 172.18.0.1
gateway db 172.18.0.1
# 3. out: masquerade. 4. in: the published port 8080 -> app:80
ip netns exec host nft -f - <<'R'
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    iifname != "cni0" tcp dport 8080 dnat to 172.18.0.2:80
  }
  chain postrouting {
    type nat hook postrouting priority srcnat;
    ip saddr 172.18.0.0/16 oifname != "cni0" masquerade
  }
}
R
web app
web db 5432
web client
echo "Ready. Try: on client curl http://203.0.113.50:8080/"
