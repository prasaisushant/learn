#!/usr/bin/env bash
# A firewall between three zones.
#   pc 10.1.0.10, db 10.1.0.20 -- sw1 -- inside | fw | dmz -- web 10.2.0.80
#                                                  | outside -- internet 203.0.113.1
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need conntrack conntrack
node pc db web internet
switch sw1
router fw
cable pc eth0 sw1 port1
cable db eth0 sw1 port2
cable fw inside sw1 port3
cable fw dmz web eth0
cable fw outside internet eth0
addr pc eth0 10.1.0.10/24
addr db eth0 10.1.0.20/24
addr web eth0 10.2.0.80/24
addr internet eth0 203.0.113.1/24
addr fw inside 10.1.0.1/24
addr fw dmz 10.2.0.1/24
addr fw outside 203.0.113.50/24
gateway pc 10.1.0.1
gateway db 10.1.0.1
gateway web 10.2.0.1
web web
web web 22
web db 5432
web pc
web internet
sysctl -qw net.netfilter.nf_log_all_netns=1
cp "$(dirname "$0")/rules.nft" "$RUN/rules.nft"
ip netns exec fw nft -f "$RUN/rules.nft"
echo "Ready. Try: on fw nft list ruleset"
