#!/usr/bin/env bash
# Changes the configuration of r2.
. "$(dirname "$0")/../lib.sh"
sed -i -e 's/virtual_router_id 10/virtual_router_id 11/' -e 's/virtual_router_id 20/virtual_router_id 21/' "$RUN/r2.conf"
systemctl kill -s HUP netlab-vrrp-r2
echo "Something is broken now. Compare: on r1 ip -br addr, on r2 ip -br addr"
