#!/usr/bin/env bash
# A small internet with its own DNS: a root server, a server for "example.", and one for "shop.example.".
#   client 10.0.0.10, resolver 10.0.0.53 (unbound)
#   root 10.0.0.1, tld 10.0.0.2 (example.), ns1 10.0.0.3 and ns2 10.0.0.4 (shop.example.), web 10.0.0.80
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need named bind9
need unbound unbound
need dig bind9-dnsutils
. "$(dirname "$0")/dns.sh"
network
zones
for n in root tld ns1 ns2; do bind_start $n; done
resolver_start
web web
echo "Ready. Try: on client dig www.shop.example"
