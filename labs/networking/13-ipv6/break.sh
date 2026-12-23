#!/usr/bin/env bash
# Two faults on the routers.
. "$(dirname "$0")/../lib.sh"
sed -i 's/prefix 2001:db8:1::\/64/prefix 2001:db8:11::\/64/' "$RUN/radvd.conf"
systemctl stop netlab-radvd
service r1 radvd radvd --nodaemon --logmethod=stderr --config="$RUN/radvd.conf" --pidfile="$RUN/radvd.pid"
for n in pc phone; do ip -n $n link set eth0 down; ip -n $n link set eth0 up; done
ip -n r2 link set wan mtu 1400
ip netns exec r2 nft -f - <<'RULES'
table ip6 filter {
  chain output { type filter hook output priority 0; icmpv6 type packet-too-big drop; }
}
RULES
echo "Something is broken now. Start on pc: on pc curl -m 5 'http://[2001:db8:2::10]/'"
