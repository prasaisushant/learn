#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
systemctl stop netlab-dhcp
ip netns exec home nft flush chain ip nat postrouting
service home dhcp dnsmasq --keep-in-foreground --conf-file=/dev/null --no-resolv --no-hosts \
  --interface=lan --dhcp-authoritative --dhcp-leasefile="$RUN/leases2" \
  --dhcp-range=192.168.1.100,192.168.1.199,12h --dhcp-option=option:router,192.168.1.254 \
  --address=/shop.example/203.0.113.1
echo "Broken. After a restart, the laptop cannot open http://shop.example/"
