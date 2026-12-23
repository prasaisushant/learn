#!/usr/bin/env bash
# Two faults: one at the company, one at a provider.
. "$(dirname "$0")/../lib.sh"
cli="$(dirname "$0")/../cli"
"$cli" r1 -c "configure terminal" -c "no ip prefix-list OURS permit 198.51.100.0/24" -c "ip prefix-list OURS permit 198.51.0.0/16" >/dev/null 2>&1
"$cli" isp2 -c "configure terminal" -c "router bgp 65020" -c "no neighbor 10.0.20.1 remote-as 65001" \
  -c "neighbor 10.0.20.1 remote-as 65002" -c "address-family ipv4 unicast" -c "neighbor 10.0.20.1 activate" >/dev/null 2>&1
"$cli" r1 -c "clear bgp * soft out" >/dev/null 2>&1
echo "Something is broken now. Start on pc: on pc curl -m 5 http://203.0.113.10/"
