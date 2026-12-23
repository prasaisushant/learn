#!/usr/bin/env bash
# A web server behind a firewall. One friendly visitor and one attacker. Everything stays inside this machine.
#   friend 203.0.113.10, attacker 203.0.113.66 -- net1 -- 203.0.113.1 fw 10.2.0.1 -- web 10.2.0.80
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need nmap nmap
need hping3 hping3
node friend attacker web
switch net1
router fw
cable friend eth0 net1 port1
cable attacker eth0 net1 port2
cable fw outside net1 port3
cable fw dmz web eth0
addr friend eth0 203.0.113.10/24
addr attacker eth0 203.0.113.66/24
addr fw outside 203.0.113.1/24
addr fw dmz 10.2.0.1/24
addr web eth0 10.2.0.80/24
gateway friend 203.0.113.1
gateway attacker 203.0.113.1
gateway web 10.2.0.1
# The rest of the internet: packets go there and nobody answers
gateway fw 203.0.113.254
ip -n fw neigh add 203.0.113.254 lladdr 02:00:00:00:fe:fe dev outside
web web
web web 8080
web web 5432
web web 3306 127.0.0.1
sysctl -qw net.netfilter.nf_log_all_netns=1
cp "$(dirname "$0")/guard.nft" "$RUN/guard.nft"
echo "Ready. Try: on attacker nmap -Pn -n 10.2.0.80"
