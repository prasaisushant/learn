#!/usr/bin/env bash
# Two classes on the slow line: voice first, the rest shares fairly. Run setup.sh first.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
t() { ip netns exec r1 tc "$@"; }
t qdisc del dev wan root 2>/dev/null || true
t qdisc add dev wan root handle 1: htb default 20
t class add dev wan parent 1: classid 1:1 htb rate 9500kbit
t class add dev wan parent 1:1 classid 1:10 htb rate 1mbit ceil 2mbit prio 0
t class add dev wan parent 1:1 classid 1:20 htb rate 8500kbit ceil 9500kbit prio 1
t qdisc add dev wan parent 1:10 handle 10: pfifo limit 50
t qdisc add dev wan parent 1:20 handle 20: fq_codel
t filter add dev wan parent 1: protocol ip prio 1 u32 match ip dsfield 0xb8 0xfc flowid 1:10
echo "Ready. Try: on r1 tc -s class show dev wan"
