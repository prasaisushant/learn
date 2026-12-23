#!/usr/bin/env bash
# One client, one server, one router between them.
#   client 10.1.0.10 -- r1 -- 10.2.0.10 server (web on port 80, admin page on 8080, echo over UDP 9000)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need socat socat
node client server
router r1
cable client eth0 r1 lan
cable r1 srv server eth0
addr client eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 srv 10.2.0.1/24
addr server eth0 10.2.0.10/24
gateway client 10.1.0.1
gateway server 10.2.0.1
web server
web server 8080
service server echo socat UDP-RECVFROM:9000,fork EXEC:cat
echo "Ready. Try: on client curl http://10.2.0.10/"
