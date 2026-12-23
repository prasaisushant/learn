#!/usr/bin/env bash
# Three services with three different faults.
. "$(dirname "$0")/../lib.sh"
systemctl stop netlab-web-server-80 netlab-echo
web server 80 127.0.0.1
ip netns exec r1 nft -f - <<'RULES'
table ip filter {
  chain forward { type filter hook forward priority 0; tcp dport 8080 drop; }
}
RULES
echo "Something is broken now. Start on client: ports 80 (TCP), 8080 (TCP) and 9000 (UDP) of 10.2.0.10"
