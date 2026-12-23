#!/usr/bin/env bash
# The whole way from a computer to a website.
#   pc 192.168.10.20, colleague 192.168.10.21 -- sw1 (VLAN 10) -- 192.168.10.1 r1 (NAT) 203.0.113.2 -- isp
#   isp -- dns 198.51.100.53
#   isp -- 192.0.2.1 fw 10.80.0.1 -- web 10.80.0.80 (public address 192.0.2.80)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
. "$(dirname "$0")/../pki.sh"
start_lab
need nginx nginx
need dnsmasq dnsmasq-base
need dig bind9-dnsutils
node pc colleague dns web
switch sw1
router r1 isp fw
cable pc eth0 sw1 port1
cable colleague eth0 sw1 port2
cable r1 lan sw1 port3
cable r1 wan isp to-r1
cable dns eth0 isp to-dns
cable fw outside isp to-fw
cable web eth0 fw dmz
ip -n sw1 link set br0 type bridge vlan_filtering 1
for p in port1 port2 port3; do
  bridge -n sw1 vlan del vid 1 dev $p
  bridge -n sw1 vlan add vid 10 dev $p pvid untagged
done
addr pc eth0 192.168.10.20/24
addr colleague eth0 192.168.10.21/24
addr r1 lan 192.168.10.1/24
addr r1 wan 203.0.113.2/30
addr isp to-r1 203.0.113.1/30
addr isp to-dns 198.51.100.1/24
addr isp to-fw 192.0.2.254/24
addr dns eth0 198.51.100.53/24
addr fw outside 192.0.2.1/24 192.0.2.80/32
addr fw dmz 10.80.0.1/24
addr web eth0 10.80.0.80/24
gateway pc 192.168.10.1
gateway colleague 192.168.10.1
gateway r1 203.0.113.1
gateway dns 198.51.100.1
gateway fw 192.0.2.254
gateway web 10.80.0.1
ip netns exec r1 nft -f - <<'R'
table ip nat {
  chain postrouting {
    type nat hook postrouting priority srcnat;
    oifname "wan" masquerade
  }
}
R
ip netns exec fw nft -f - <<'R'
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    ip daddr 192.0.2.80 tcp dport { 80, 443 } dnat to 10.80.0.80
  }
}
table inet filter {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "outside" oifname "dmz" tcp dport { 80, 443 } accept
    icmp type { echo-request, destination-unreachable } accept
    iifname "dmz" oifname "outside" accept
  }
}
R
nameserver pc 198.51.100.53
nameserver colleague 198.51.100.53
echo "192.0.2.80 www.shop.example" > "$RUN/zone"
service dns dns dnsmasq -k -C /dev/null --no-resolv --no-hosts --addn-hosts="$RUN/zone" --user=root --pid-file --log-facility=-
pki_init
issue www www.shop.example DNS:www.shop.example
trust pc
trust colleague
mkdir -p "$RUN/site"
echo "hello from the shop" > "$RUN/site/index.html"
head -c 300000 /dev/zero | tr '\0' x > "$RUN/site/big.txt"
cat > "$RUN/nginx.conf" <<C
worker_processes 1;
pid $RUN/nginx.pid;
error_log $RUN/error.log;
events {}
http {
  access_log $RUN/access.log;
  default_type text/plain;
  server {
    listen 80;
    return 301 https://\$host\$request_uri;
  }
  server {
    listen 443 ssl;
    http2 on;
    server_name www.shop.example;
    ssl_certificate $PKI/www.chain.pem;
    ssl_certificate_key $PKI/www.key;
    root $RUN/site;
  }
}
C
service web nginx nginx -c "$RUN/nginx.conf" -g "daemon off;"
sleep 1
echo "Ready. Try: on pc curl https://www.shop.example/"
