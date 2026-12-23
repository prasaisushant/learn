#!/usr/bin/env bash
# Two faults: the monitoring gets no values and no messages.
. "$(dirname "$0")/../lib.sh"
sed -i 's#rocommunity lab-read 10.9.0.0/24#rocommunity lab-read 10.8.0.0/24#' "$RUN/snmpd.conf"
systemctl kill -s HUP netlab-snmpd
ip netns exec mon nft -f - <<'RULES'
table inet filter {
  chain input { type filter hook input priority 0; policy drop;
    ct state established,related accept
    iifname "lo" accept
    icmp type echo-request accept
    tcp dport 80 accept
    udp dport { 123, 2055 } accept
  }
}
RULES
echo "Something is broken now. The monitoring (mon) shows r1 in red, and no new log lines arrive."
