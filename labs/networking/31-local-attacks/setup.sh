#!/usr/bin/env bash
# One switch, two honest computers, a router, and an attacker. All attacks stay inside this machine.
#   pc 10.1.0.10 (port1), server 10.1.0.80 (port2), r1 10.1.0.1 (port3), attacker 10.1.0.66 (port4) -- sw1
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need arpspoof dsniff
need arping iputils-arping
node pc server attacker
router r1
switch sw1
cable pc eth0 sw1 port1
cable server eth0 sw1 port2
cable r1 lan sw1 port3
cable attacker eth0 sw1 port4
addr pc eth0 10.1.0.10/24
addr server eth0 10.1.0.80/24
addr r1 lan 10.1.0.1/24
addr attacker eth0 10.1.0.66/24
for n in pc server attacker; do gateway $n 10.1.0.1; done
web server
web attacker
ip netns exec attacker sysctl -qw net.ipv4.ip_forward=1 net.ipv4.conf.all.send_redirects=0 net.ipv4.conf.eth0.send_redirects=0
echo "Ready. Try: on pc curl http://10.1.0.80/"
