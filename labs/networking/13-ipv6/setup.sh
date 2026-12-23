#!/usr/bin/env bash
# IPv6 with automatic addresses.
#   pc (SLAAC) -- sw1 -- 2001:db8:1::1 r1 2001:db8:f::1 -- 2001:db8:f::2 r2 -- 2001:db8:2::10 server
#   phone (SLAAC) -- sw1
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need radvd radvd
IPV6=1
node pc phone server
router r1 r2
switch sw1
cable pc eth0 sw1 port1
cable phone eth0 sw1 port2
cable r1 lan sw1 port3
cable r1 wan r2 wan
cable r2 lan server eth0
addr r1 lan 2001:db8:1::1/64
addr r1 wan 2001:db8:f::1/64
addr r2 wan 2001:db8:f::2/64
addr r2 lan 2001:db8:2::1/64
addr server eth0 2001:db8:2::10/64
gateway server 2001:db8:2::1
ip -n r1 route add 2001:db8:2::/64 via 2001:db8:f::2
ip -n r2 route add 2001:db8:1::/64 via 2001:db8:f::1
cat > "$RUN/radvd.conf" <<'CONF'
interface lan {
  AdvSendAdvert on;
  MinRtrAdvInterval 5;
  MaxRtrAdvInterval 15;
  prefix 2001:db8:1::/64 {
    AdvOnLink on;
    AdvAutonomous on;
  };
  RDNSS 2001:db8:2::10 { };
};
CONF
service r1 radvd radvd --nodaemon --logmethod=stderr --config="$RUN/radvd.conf" --pidfile="$RUN/radvd.pid"
web server
head -c 300000 /dev/zero > "$RUN/www/server/big"
echo "Ready. Try: on pc ip -6 -br addr"
