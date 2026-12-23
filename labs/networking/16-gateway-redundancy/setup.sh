#!/usr/bin/env bash
# Two routers share one gateway address with VRRP.
#   pc, printer -- sw1 -- r1 (.2) and r2 (.3), together 10.1.0.1 -- sw2 -- server
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need keepalived keepalived
node pc printer server
switch sw1 sw2
router r1 r2
cable pc eth0 sw1 port1
cable printer eth0 sw1 port2
cable r1 lan sw1 port3
cable r2 lan sw1 port4
cable r1 wan sw2 port1
cable r2 wan sw2 port2
cable server eth0 sw2 port3
addr pc eth0 10.1.0.10/24
addr printer eth0 10.1.0.11/24
addr r1 lan 10.1.0.2/24
addr r2 lan 10.1.0.3/24
addr r1 wan 10.2.0.2/24
addr r2 wan 10.2.0.3/24
addr server eth0 10.2.0.10/24
gateway pc 10.1.0.1
gateway printer 10.1.0.1
gateway server 10.2.0.1
vrrp() {
  cat <<CONF
global_defs {
  router_id $1
}
vrrp_sync_group BOTH {
  group { LAN WAN }
}
vrrp_instance LAN {
  interface lan
  state BACKUP
  virtual_router_id 10
  priority $2
  advert_int 1
  virtual_ipaddress { 10.1.0.1/24 }
}
vrrp_instance WAN {
  interface wan
  state BACKUP
  virtual_router_id 20
  priority $2
  advert_int 1
  virtual_ipaddress { 10.2.0.1/24 }
}
CONF
}
vrrp r1 110 > "$RUN/r1.conf"
vrrp r2 100 > "$RUN/r2.conf"
for r in r1 r2; do
  service $r "vrrp-$r" keepalived --dont-fork --log-console --vrrp --use-file "$RUN/$r.conf" \
    --pid "$RUN/$r.pid" --vrrp_pid "$RUN/$r-vrrp.pid"
done
web server
echo "Ready. Wait 5 seconds. Then try: on r1 ip -br addr"
