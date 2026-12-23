#!/usr/bin/env bash
# Somebody worked on the rules last night.
. "$(dirname "$0")/../lib.sh"
python3 - "$RUN/rules.nft" <<'PY'
import sys
path = sys.argv[1]
text = open(path).read()
text = text.replace(
    '    iifname "inside" oifname "outside" accept\n',
    '    ip saddr 10.1.0.0/24 ip daddr 10.2.0.0/24 drop\n    iifname "inside" oifname "outside" accept\n')
text = text.replace('ip saddr 10.2.0.80 ip daddr 10.1.0.20 tcp dport 5432', 'ip saddr 10.2.0.80 ip daddr 10.1.0.20 tcp sport 5432')
open(path, "w").write(text)
PY
ip netns exec fw nft -f "$RUN/rules.nft"
echo "Something is broken now."
echo "1. on pc curl -m 3 http://10.2.0.80/         (inside to the web server)"
echo "2. on web curl -m 3 http://10.1.0.20:5432/   (web server to the database)"
echo "3. on internet curl -m 3 http://203.0.113.50/ still works"
