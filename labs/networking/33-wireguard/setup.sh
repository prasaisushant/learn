#!/usr/bin/env bash
# Two WireGuard tunnels to an office gateway.
#   laptop 192.168.7.20 -- home (NAT) 198.51.100.7 -- isp -- 203.0.113.50 gw 10.5.0.1 -- files 10.5.0.10
#   branch 203.0.113.90 (with its own network 10.6.0.0/24, printer 10.6.0.10) -- isp
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need wg wireguard-tools
node laptop files printer
router home isp gw branch
cable laptop eth0 home lan
cable home wan isp home
cable gw wan isp office
cable branch wan isp branch
cable gw lan files eth0
cable branch lan printer eth0
addr laptop eth0 192.168.7.20/24
addr home lan 192.168.7.1/24
addr home wan 198.51.100.7/24
addr isp home 198.51.100.1/24
addr isp office 203.0.113.49/28
addr gw wan 203.0.113.50/28
addr isp branch 203.0.113.81/28
addr branch wan 203.0.113.90/28
addr gw lan 10.5.0.1/24
addr files eth0 10.5.0.10/24
addr branch lan 10.6.0.1/24
addr printer eth0 10.6.0.10/24
gateway laptop 192.168.7.1
gateway home 198.51.100.1
gateway gw 203.0.113.49
gateway branch 203.0.113.81
gateway files 10.5.0.1
gateway printer 10.6.0.1
ip netns exec home nft 'table ip nat { chain post { type nat hook postrouting priority srcnat; oifname "wan" masquerade; }; }'
web files
web printer
umask 077
mkdir -p "$RUN/wg"
for n in laptop gw branch; do
  wg genkey > "$RUN/wg/$n.key"
  wg pubkey < "$RUN/wg/$n.key" > "$RUN/wg/$n.pub"
done
key() { cat "$RUN/wg/$1"; }
conf() { mkdir -p "/etc/netns/$1/wireguard"; cat > "/etc/netns/$1/wireguard/wg0.conf"; }
conf gw <<C
[Interface]
Address = 10.99.0.1/24
ListenPort = 51820
PrivateKey = $(key gw.key)

# laptop
[Peer]
PublicKey = $(key laptop.pub)
AllowedIPs = 10.99.0.2/32

# branch
[Peer]
PublicKey = $(key branch.pub)
AllowedIPs = 10.99.0.3/32, 10.6.0.0/24
Endpoint = 203.0.113.90:51820
C
conf laptop <<C
[Interface]
Address = 10.99.0.2/24
PrivateKey = $(key laptop.key)

[Peer]
PublicKey = $(key gw.pub)
AllowedIPs = 10.99.0.0/24, 10.5.0.0/24, 10.6.0.0/24
Endpoint = 203.0.113.50:51820
PersistentKeepalive = 25
C
conf branch <<C
[Interface]
Address = 10.99.0.3/24
ListenPort = 51820
PrivateKey = $(key branch.key)

[Peer]
PublicKey = $(key gw.pub)
AllowedIPs = 10.99.0.0/24, 10.5.0.0/24
Endpoint = 203.0.113.50:51820
C
for n in gw laptop branch; do ip netns exec $n wg-quick up wg0 2>/dev/null; done
echo "Ready. Try: on laptop curl http://10.5.0.10/   and   on gw wg show"
