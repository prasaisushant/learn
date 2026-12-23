#!/usr/bin/env bash
# A certificate authority, a public page, and an interface that only lets in users with a certificate (mutual TLS).
#   client 10.1.0.10 -- r1 -- 10.2.0.80 web (www.shop.example, api.shop.example)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need nginx nginx
need curl curl
. "$(dirname "$0")/../pki.sh"
node client web
router r1
cable client eth0 r1 lan
cable r1 srv web eth0
addr client eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 srv 10.2.0.1/24
addr web eth0 10.2.0.80/24
gateway client 10.1.0.1
gateway web 10.2.0.1
mkdir -p /etc/netns/client "$RUN/site"
echo "10.2.0.80 www.shop.example api.shop.example" > /etc/netns/client/hosts
echo "hello from the shop" > "$RUN/site/index.html"
pki_init
issue www www.shop.example DNS:www.shop.example,DNS:shop.example
issue api api.shop.example DNS:api.shop.example
issue anna anna email:anna@shop.example clientAuth
issue ben ben email:ben@shop.example clientAuth
trust client

# The list of revoked certificates (CRL). At the beginning it is empty.
cat > "$PKI/ca.cnf" <<CONF
[ca]
default_ca = lab
[lab]
database = $PKI/index.txt
certificate = $PKI/inter.pem
private_key = $PKI/inter.key
default_md = sha256
default_crl_days = 30
CONF
: > "$PKI/index.txt"
openssl ca -config "$PKI/ca.cnf" -gencrl -out "$PKI/inter.crl" 2>/dev/null
openssl ca -config <(sed -e 's/inter\./root./g' -e 's/index.txt/index-root.txt/' "$PKI/ca.cnf"; : > "$PKI/index-root.txt") \
  -gencrl -out "$PKI/root.crl" 2>/dev/null
cat "$PKI/inter.crl" "$PKI/root.crl" > "$PKI/all.crl"
cat "$PKI/inter.pem" "$PKI/root.pem" > "$PKI/ca-chain.pem"

cat > "$RUN/nginx.conf" <<CONF
worker_processes 1;
pid $RUN/nginx.pid;
error_log $RUN/error.log info;
events {}
http {
  access_log $RUN/access.log;
  default_type text/plain;
  server {
    listen 443 ssl default_server;
    server_name www.shop.example;
    ssl_certificate $PKI/www.chain.pem;
    ssl_certificate_key $PKI/www.key;
    root $RUN/site;
  }
  server {
    listen 443 ssl;
    server_name api.shop.example;
    ssl_certificate $PKI/api.chain.pem;
    ssl_certificate_key $PKI/api.key;
    ssl_client_certificate $PKI/ca-chain.pem;
    ssl_verify_client on;
    ssl_verify_depth 2;
    ssl_crl $PKI/all.crl;
    location / { return 200 "hello \$ssl_client_s_dn\n"; }
  }
}
CONF
service web nginx nginx -c "$RUN/nginx.conf" -g "daemon off;"
echo "Ready. Try: on client curl https://www.shop.example/"
