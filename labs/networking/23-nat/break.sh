#!/usr/bin/env bash
# Two faults in the rules of the router.
. "$(dirname "$0")/../lib.sh"
ip netns exec nat nft -f - <<'RULES'
flush table ip nat
table ip nat {
  chain prerouting {
    ip daddr 203.0.113.51 dnat to 192.168.1.12
    ip daddr 203.0.113.50 tcp dport 80 dnat to 192.168.1.8:80
  }
  chain postrouting {
    ip saddr 192.168.1.12 oifname "wan" snat to 203.0.113.51
    ip protocol tcp oifname "wan" masquerade to :2000-2003
    oifname "wan" masquerade
  }
}
RULES
ip netns exec nat conntrack -F >/dev/null 2>&1
echo "Something is broken now."
echo "1. From outside: on internet curl -m 3 http://203.0.113.50/"
echo "2. From inside, eight downloads at the same time:"
echo "   on pc1 bash -c 'for i in 1 2 3 4 5 6 7 8; do (curl -s -m 5 --limit-rate 1k -o /dev/null http://203.0.113.1/slow && echo ok || echo failed) & done; wait'"
