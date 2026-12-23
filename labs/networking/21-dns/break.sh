#!/usr/bin/env bash
# Two faults: one at the client, one at the name servers.
. "$(dirname "$0")/../lib.sh"
echo "nameserver 10.0.0.35" > /etc/netns/client/resolv.conf
echo "new IN A 10.0.0.80" >> /etc/netns/ns1/bind/db.shop.example
systemctl kill -s HUP netlab-named-ns1
systemctl kill -s HUP netlab-unbound
echo "Something is broken now. Start on client: on client curl -m 5 http://www.shop.example/"
echo "Second message: 'The new address new.shop.example works for some people and not for others.'"
