#!/usr/bin/env bash
# Let BGP EVPN tell the routers which MAC address is where, instead of flooding. Run setup.sh first.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
for n in r1 r2; do
  for v in 100 200; do
    bridge -n "$n" fdb del 00:00:00:00:00:00 dev "vxlan$v" 2>/dev/null || true
    bridge -n "$n" link set dev "vxlan$v" learning off
    ip -n "$n" link set "vxlan$v" type vxlan nolearning
  done
done
speaker() { # NODE OWN OTHER
  frr "$1" "bgpd" <<C
hostname $1
router bgp 65000
 bgp router-id $2
 no bgp default ipv4-unicast
 neighbor $3 remote-as 65000
 neighbor $3 update-source $2
 address-family l2vpn evpn
  neighbor $3 activate
  advertise-all-vni
 exit-address-family
C
}
speaker r1 192.0.2.1 198.51.100.1
speaker r2 198.51.100.1 192.0.2.1
echo "Ready. Try: sudo ./cli r1 -c 'show bgp l2vpn evpn'"
