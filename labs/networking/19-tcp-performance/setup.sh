#!/usr/bin/env bash
# A long, fast line: 100 Mbit/s and 80 ms there and back.
#   client 10.1.0.10 -- r1 ====== r2 -- 10.2.0.10 server (iperf3, web with a file "big")
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need iperf3 iperf3
modprobe -q sch_netem || { echo "Missing kernel module sch_netem. Install: sudo apt install linux-modules-extra-$(uname -r)" >&2; exit 1; }
node client server
router r1 r2
cable client eth0 r1 lan
cable r1 wan r2 wan
cable r2 lan server eth0
addr client eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 wan 10.0.0.1/30
addr r2 wan 10.0.0.2/30
addr r2 lan 10.2.0.1/24
addr server eth0 10.2.0.10/24
gateway client 10.1.0.1
gateway r1 10.0.0.2
gateway r2 10.0.0.1
gateway server 10.2.0.1
# Every packet over the long line waits 40 ms in each direction.
ip netns exec r1 tc qdisc add dev wan root netem delay 40ms rate 100mbit limit 5000
ip netns exec r2 tc qdisc add dev wan root netem delay 40ms rate 100mbit limit 5000
web server
head -c 3000000 /dev/zero > "$RUN/www/server/big"
service server iperf3 iperf3 -s
echo "Ready. Try: on client ping -c 3 10.2.0.10"
