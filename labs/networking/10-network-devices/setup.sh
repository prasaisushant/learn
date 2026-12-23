#!/usr/bin/env bash
# Two routers with a command line like that of Cisco devices. r1 is not configured yet.
#   pc 10.10.1.10 -- r1 -- 10.10.12.0/30 -- r2 -- 10.10.2.10 server
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need lldpd lldpd
node pc server
router r1 r2
cable pc eth0 r1 lan
cable r1 wan r2 wan
cable r2 lan server eth0
addr pc eth0 10.10.1.10/24
addr server eth0 10.10.2.10/24
gateway pc 10.10.1.1
gateway server 10.10.2.1
frr r1 "" <<'CONF' &
hostname r1
CONF
frr r2 "" <<'CONF' &
hostname r2
interface lan
 description server room
 ip address 10.10.2.1/24
exit
interface wan
 description line to r1
 ip address 10.10.12.2/30
exit
ip route 10.10.1.0/24 10.10.12.1
CONF
wait
for r in r1 r2; do
  echo "configure system hostname $r" > "$RUN/lldp-$r.conf"
  service "$r" "lldpd-$r" lldpd -d -u "$RUN/lldp-$r.sock" -O "$RUN/lldp-$r.conf" -c
done
web server
echo "Ready. r2 is configured, r1 is empty. Try: sudo ./cli r1"
