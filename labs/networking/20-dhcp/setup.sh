#!/usr/bin/env bash
# DHCP for two networks from one server. r1 is a relay.
#   pc, phone, printer -- sw1 -- 10.1.0.1 r1 10.9.0.1 -- 10.9.0.10 dhcp
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need dnsmasq dnsmasq-base
need udhcpc udhcpc
node pc phone printer dhcp
switch sw1
router r1
cable pc eth0 sw1 port1
cable phone eth0 sw1 port2
cable printer eth0 sw1 port3
cable r1 lan sw1 port4
cable r1 srv dhcp eth0
addr r1 lan 10.1.0.1/24
addr r1 srv 10.9.0.1/24
addr dhcp eth0 10.9.0.10/24
gateway dhcp 10.9.0.1
cat > "$RUN/dhcp.conf" <<'CONF'
port=0
log-dhcp
dhcp-authoritative
dhcp-range=set:office,10.1.0.100,10.1.0.150,255.255.255.0,1h
dhcp-option=tag:office,option:router,10.1.0.1
dhcp-option=tag:office,option:dns-server,10.9.0.53
dhcp-option=tag:office,option:domain-name,corp.example
dhcp-host=02:00:00:00:00:05,10.1.0.20,printer
CONF
service dhcp dhcp dnsmasq --keep-in-foreground --log-facility=- --conf-file="$RUN/dhcp.conf" --dhcp-leasefile="$RUN/leases"
service r1 relay dnsmasq --keep-in-foreground --log-facility=- --conf-file=/dev/null --port=0 --dhcp-relay=10.1.0.1,10.9.0.10
echo "Ready. The computers have no address yet. Try: sudo ./get-address pc"
