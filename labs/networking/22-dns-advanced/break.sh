#!/usr/bin/env bash
# Somebody forgot something at the zone shop.example.
. "$(dirname "$0")/../lib.sh"
. "$(dirname "$0")/../21-dns/dns.sh"
. "$(dirname "$0")/sign.sh"
sed -i 's/2026122301 ; serial/2026122302 ; serial/' /etc/netns/ns1/bind/db.shop.example
sign ns1 shop.example db.shop.example now-1h
systemctl kill -s HUP netlab-named-ns1
sleep 2
systemctl kill -s HUP netlab-unbound
echo "Something is broken now. Start on client: on client curl -m 5 http://www.shop.example/"
