#!/usr/bin/env bash
# Two faults: the pool, and a foreign server in the network.
. "$(dirname "$0")/../lib.sh"
sed -i 's/10.1.0.100,10.1.0.150/10.1.0.100,10.1.0.100/' "$RUN/dhcp.conf"
systemctl stop netlab-dhcp
echo "4102444800 02:00:00:00:00:77 10.1.0.100 old-laptop *" > "$RUN/leases"
service dhcp dhcp dnsmasq --keep-in-foreground --log-facility=- --conf-file="$RUN/dhcp.conf" --dhcp-leasefile="$RUN/leases"
ip -n phone addr add 192.168.0.1/24 dev eth0
service phone rogue dnsmasq --keep-in-foreground --conf-file=/dev/null --port=0 --dhcp-authoritative \
  --dhcp-range=192.168.0.100,192.168.0.199,1h --dhcp-leasefile="$RUN/leases-phone"
ip -n pc addr flush dev eth0
echo "Something is broken now. The pc was restarted. Try: sudo ./get-address pc"
