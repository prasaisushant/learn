#!/usr/bin/env bash
# break.sh NUMBER     one fault, 1 to 12
# break.sh random     one fault, and you are not told which one
. "$(dirname "$0")/../lib.sh"
n=${1:-random}
[ "$n" = random ] && n=$((RANDOM % 12 + 1))
at() { ip netns exec "$@"; }
case $n in
  1) ip -n pc route replace default via 192.168.10.254 ;;
  2) nameserver pc 198.51.100.35 ;;
  3) ip -n r1 route del default ;;
  4) at r1 nft flush chain ip nat postrouting ;;
  5) at fw ip link set outside mtu 1280
     at isp ip link set to-fw mtu 1280
     at isp nft 'table ip f { chain out { type filter hook output priority 0; icmp type destination-unreachable drop; }; }'
     at fw nft 'table ip g { chain out { type filter hook output priority 0; icmp type destination-unreachable drop; }; }' ;;
  6) at fw nft flush chain inet filter forward
     at fw nft 'add rule inet filter forward ct state established,related accept; add rule inet filter forward tcp dport 80 accept; add rule inet filter forward icmp type echo-request accept' ;;
  7) systemctl stop netlab-nginx ;;
  8) echo "192.0.2.90 www.shop.example" > "$RUN/zone"; systemctl kill -s HUP netlab-dns ;;
  9) at colleague sysctl -qw net.ipv4.ip_forward=0
     ip -n colleague addr add 192.168.10.1/24 dev eth0
     # Say again and again "192.168.10.1 is me", as long as the wrong address is there
     service colleague dup bash -c 'while ip addr show dev eth0 | grep -q "192.168.10.1/24"; do arping -c 1 -U -S 192.168.10.1 -I eth0 192.168.10.1; sleep 3; done' ;;
  10) at r1 tc qdisc add dev wan root netem loss 20% ;;
  11) bridge -n sw1 vlan del vid 10 dev port1; bridge -n sw1 vlan add vid 20 dev port1 pvid untagged ;;
  12) . "$(dirname "$0")/../pki.sh"
      issue www www.shop.example DNS:www.shop.example serverAuth -not_before 20250101000000Z -not_after 20260101000000Z
      systemctl kill -s HUP netlab-nginx ;;
  *) echo "1 to 12, or random"; exit 1 ;;
esac
[ "${1:-random}" = random ] && echo "$n" > "$RUN/answer"
echo "Something is broken now. On pc: curl -m 5 https://www.shop.example/ and curl -m 5 -o /dev/null https://www.shop.example/big.txt"
[ "${1:-random}" = random ] && echo "The number of the fault is in $RUN/answer. Do not look before you have found it."
true
