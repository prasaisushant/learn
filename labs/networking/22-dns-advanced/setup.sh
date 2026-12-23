#!/usr/bin/env bash
# The small internet of lab 21, but all zones are signed with DNSSEC, and the resolver checks the signatures.
# It also answers over TLS on port 853.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need named bind9
need unbound unbound
need dig bind9-dnsutils
. "$(dirname "$0")/../21-dns/dns.sh"
. "$(dirname "$0")/sign.sh"
network
zones
sign_all
for n in root tld ns1 ns2; do bind_start $n; done
resolver_conf
u=/etc/netns/resolver/unbound
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 30 -subj "/CN=dns.example" \
  -addext "subjectAltName=DNS:dns.example,IP:10.0.0.53" -keyout $u/key.pem -out $u/cert.pem 2>/dev/null
chgrp unbound $u/key.pem
chmod 640 $u/key.pem
sed -i -e 's/module-config: "iterator"/module-config: "validator iterator"/' \
  -e '/^remote-control/i\  trust-anchor-file: "/etc/unbound/root.key"\n  val-log-level: 2\n  interface: 0.0.0.0@853\n  tls-port: 853\n  tls-service-key: "/etc/unbound/key.pem"\n  tls-service-pem: "/etc/unbound/cert.pem"' $u/unbound.conf
service resolver unbound unbound -d -c /etc/unbound/unbound.conf
web web
echo "Ready. Try: on client dig +dnssec www.shop.example"
