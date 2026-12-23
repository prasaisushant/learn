#!/usr/bin/env bash
# A client, a router, and a server with DNS and a web page.
#   client 10.7.1.2 -- 10.7.1.1 r1 10.7.2.1 -- 10.7.2.2 server (web.lab.test)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need dnsmasq dnsmasq-base
need tcpdump tcpdump
node client server
router r1
cable client eth0 r1 left
cable r1 right server eth0
addr client eth0 10.7.1.2/24
addr r1 left 10.7.1.1/24
addr r1 right 10.7.2.1/24
addr server eth0 10.7.2.2/24
gateway client 10.7.1.1
gateway server 10.7.2.1
nameserver client 10.7.2.2
service server dns dnsmasq --keep-in-foreground --conf-file=/dev/null --no-resolv --no-hosts \
  --address=/web.lab.test/10.7.2.2
web server
echo "Ready. Try: sudo ip netns exec client curl http://web.lab.test/"
