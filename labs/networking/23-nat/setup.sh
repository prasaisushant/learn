#!/usr/bin/env bash
# A router with source NAT, port forwarding and one-to-one NAT.
#   pc1 .11, pc2 .12, web .80 -- sw1 -- 192.168.1.1 nat 203.0.113.50 (and .51) -- 203.0.113.1 internet
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need conntrack conntrack
node pc1 pc2 web internet
switch sw1
router nat
cable pc1 eth0 sw1 port1
cable pc2 eth0 sw1 port2
cable web eth0 sw1 port3
cable nat lan sw1 port4
cable nat wan internet eth0
addr pc1 eth0 192.168.1.11/24
addr pc2 eth0 192.168.1.12/24
addr web eth0 192.168.1.80/24
addr nat lan 192.168.1.1/24
addr nat wan 203.0.113.50/24 203.0.113.51/24
addr internet eth0 203.0.113.1/24
for n in pc1 pc2 web; do gateway $n 192.168.1.1; done
gateway nat 203.0.113.1
ip netns exec nat nft -f - <<'RULES'
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    ip daddr 203.0.113.51 dnat to 192.168.1.12
    ip daddr 203.0.113.50 tcp dport 80 dnat to 192.168.1.80:80
  }
  chain postrouting {
    type nat hook postrouting priority srcnat;
    ip saddr 192.168.1.12 oifname "wan" snat to 203.0.113.51
    oifname "wan" masquerade
  }
}
RULES
ip netns exec nat sysctl -qw net.netfilter.nf_conntrack_acct=1
web web
web internet
head -c 3000 /dev/zero > "$RUN/www/internet/slow"
echo "Ready. Try: on pc1 curl http://203.0.113.1/"
