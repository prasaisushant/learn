#!/usr/bin/env bash
# Two faults: one for mail, one for files.
. "$(dirname "$0")/../lib.sh"
sed -i 's/mx-host=shop.example,mail.shop.example,10/mx-host=shop.example,files.shop.example,10/' "$RUN/dns.conf"
systemctl stop netlab-dns
service dns dns dnsmasq --keep-in-foreground --conf-file="$RUN/dns.conf"
ip netns exec files nft -f - <<'RULES'
table inet filter {
  chain input { type filter hook input priority 0; policy drop;
    ct state established accept
    tcp dport 21 accept
    udp dport 69 accept
  }
}
RULES
echo "Something is broken now."
echo "1. on client swaks --to anna@shop.example --from me@elsewhere.example"
echo "2. on client curl -m 10 ftp://10.5.0.21/sw7.cfg"
