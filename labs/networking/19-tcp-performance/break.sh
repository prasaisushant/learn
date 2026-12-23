#!/usr/bin/env bash
# Two faults on the way.
. "$(dirname "$0")/../lib.sh"
ip -n r1 link set wan mtu 1400
ip -n r2 link set wan mtu 1400
for r in r1 r2; do
  ip netns exec $r nft -f - <<'RULES'
table ip filter {
  chain output { type filter hook output priority 0; icmp type destination-unreachable drop; }
}
RULES
done
echo "Something is broken now. Start on client: on client curl -m 10 -o /dev/null http://10.2.0.10/big"
