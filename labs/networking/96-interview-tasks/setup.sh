#!/usr/bin/env bash
# Builds the network for one interview task: sudo ./96-interview-tasks/setup.sh NUMBER
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
task=${1:-}
case "$task" in [1-8]) ;; *) echo "Which task? Give a number from 1 to 8." >&2; exit 1 ;; esac
start_lab

# pc -- r1 -- server, without addresses
line() {
  node pc server
  router r1
  cable pc eth0 r1 lan
  cable r1 dmz server eth0
}

case "$task" in
1)
  line
  addr pc eth0 10.1.0.10/24
  addr r1 lan 10.1.0.1/24
  addr r1 dmz 10.2.0.1/24
  addr server eth0 10.2.0.10/8
  gateway pc 10.1.0.254
  gateway server 10.2.0.1
  web server
  ;;
2)
  line
  ;;
3)
  node staff1 staff2 guest
  switch sw1
  cable staff1 eth0 sw1 port1
  cable staff2 eth0 sw1 port2
  cable guest eth0 sw1 port3
  addr staff1 eth0 10.0.10.11/24
  addr staff2 eth0 10.0.10.12/24
  addr guest eth0 10.0.10.13/24
  ;;
4)
  node pc server1 server2
  router r1 r2
  switch sw1
  cable pc eth0 r1 lan
  cable r1 to-r2 r2 to-r1
  cable r2 lan sw1 port1
  cable server1 eth0 sw1 port2
  cable server2 eth0 sw1 port3
  addr pc eth0 10.1.0.10/24
  addr r1 lan 10.1.0.1/24
  addr r1 to-r2 10.0.12.1/30
  addr r2 to-r1 10.0.12.2/30
  addr r2 lan 10.2.0.1/24
  addr server1 eth0 10.2.0.10/24
  addr server2 eth0 10.2.0.200/24
  gateway pc 10.1.0.1
  gateway server1 10.2.0.1
  gateway server2 10.2.0.1
  ip -n r1 route add 10.2.0.0/24 via 10.0.12.2
  ip -n r1 route add 10.2.0.128/25 via 10.1.0.99
  ip -n r2 route add 10.1.0.0/24 via 10.0.12.1
  web server1
  web server2
  ;;
5)
  need nft nftables
  node pc admin server
  router r1
  switch sw1
  cable pc eth0 sw1 port1
  cable admin eth0 sw1 port2
  cable r1 lan sw1 port3
  cable r1 dmz server eth0
  addr pc eth0 10.1.0.10/24
  addr admin eth0 10.1.0.5/24
  addr r1 lan 10.1.0.1/24
  addr r1 dmz 10.2.0.1/24
  addr server eth0 10.2.0.10/24
  gateway pc 10.1.0.1
  gateway admin 10.1.0.1
  gateway server 10.2.0.1
  web server
  web server 8080
  web pc
  ;;
6)
  need nft nftables
  node pc outside
  router r1
  cable pc eth0 r1 lan
  cable r1 wan outside eth0
  addr pc eth0 192.168.1.10/24
  addr r1 lan 192.168.1.1/24
  addr r1 wan 203.0.113.1/24
  addr outside eth0 203.0.113.80/24
  gateway pc 192.168.1.1
  web pc
  web outside
  ;;
7)
  need nft nftables
  node pc server
  router r1 r2
  cable pc eth0 r1 lan
  cable r1 to-r2 r2 to-r1
  cable r2 lan server eth0
  addr pc eth0 10.1.0.10/24
  addr r1 lan 10.1.0.1/24
  addr r1 to-r2 10.0.12.1/30
  addr r2 to-r1 10.0.12.2/30
  addr r2 lan 10.2.0.1/24
  addr server eth0 10.2.0.10/24
  gateway pc 10.1.0.1
  gateway server 10.2.0.1
  ip -n r1 route add 10.2.0.0/24 via 10.0.12.2
  ip -n r2 route add 10.1.0.0/24 via 10.0.12.1
  ip -n r1 link set to-r2 mtu 1400
  ip -n r2 link set to-r1 mtu 1400
  ip netns exec r2 nft -f - <<'RULES'
table inet guard {
  chain output {
    type filter hook output priority 0; policy accept;
    icmp type destination-unreachable drop
  }
}
RULES
  web server
  head -c 2000000 /dev/zero > "$RUN/www/server/big.bin"
  ;;
8)
  need nft nftables
  line
  addr pc eth0 10.1.0.10/24
  addr r1 lan 10.1.0.1/24
  addr r1 dmz 10.2.0.1/24
  addr server eth0 10.2.0.10/24
  gateway pc 10.1.0.1
  gateway server 10.2.0.1
  web server 7001
  ip netns exec r1 nft -f - <<'RULES'
table inet guard {
  chain forward {
    type filter hook forward priority 0; policy accept;
    tcp dport 7003 drop
    tcp dport 7004 reject with icmpx type admin-prohibited
  }
}
RULES
  ;;
esac
echo "Task $task is ready."
