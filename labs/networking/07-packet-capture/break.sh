#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
ip netns exec server nft -f - <<'RULES'
table inet lab {
  chain in {
    type filter hook input priority 0;
    tcp dport 80 tcp flags syn drop
  }
}
RULES
tc -n r1 qdisc add dev right root netem delay 300ms
echo "Broken. http://web.lab.test/ does not open, and every name lookup is slow."
