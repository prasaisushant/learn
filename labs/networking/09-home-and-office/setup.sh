#!/usr/bin/env bash
# A home network: a router that does DHCP, DNS and address translation.
#   laptop, camera -- sw1 -- 192.168.1.1 home 203.0.113.50 -- 203.0.113.1 internet (web server)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need dnsmasq dnsmasq-base
need udhcpc udhcpc
node laptop camera internet
switch sw1
router home
cable laptop eth0 sw1 port1
cable camera eth0 sw1 port2
cable home lan sw1 port3
cable home wan internet eth0
addr home lan 192.168.1.1/24
addr home wan 203.0.113.50/24
addr internet eth0 203.0.113.1/24
gateway home 203.0.113.1
service home dhcp dnsmasq --keep-in-foreground --conf-file=/dev/null --no-resolv --no-hosts \
  --interface=lan --dhcp-authoritative --dhcp-leasefile="$RUN/leases" \
  --dhcp-range=192.168.1.100,192.168.1.199,12h \
  --dhcp-host=02:00:00:00:00:03,192.168.1.20 \
  --address=/shop.example/203.0.113.1
ip netns exec home nft -f - <<'RULES'
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    iifname "wan" tcp dport 8080 dnat to 192.168.1.20:80
  }
  chain postrouting {
    type nat hook postrouting priority srcnat;
    oifname "wan" masquerade
  }
}
table inet filter {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "lan" oifname "wan" accept
    ct status dnat accept
  }
}
RULES
web internet
web camera
echo "Ready. The computers have no address yet. Try: sudo ./get-address laptop"
