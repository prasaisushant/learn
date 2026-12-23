#!/usr/bin/env bash
# One web server with two names and two certificates.
#   client 10.1.0.10 -- r1 -- 10.2.0.80 web (nginx: www.shop.example, blog.shop.example)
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
mkdir -p /etc/netns/client "$RUN/www-site" "$RUN/blog-site"
echo "10.2.0.80 www.shop.example blog.shop.example" > /etc/netns/client/hosts
echo "hello from the shop" > "$RUN/www-site/index.html"
echo "hello from the blog" > "$RUN/blog-site/index.html"
pki_init
issue www www.shop.example DNS:www.shop.example,DNS:shop.example
issue blog blog.shop.example DNS:blog.shop.example
trust client
cat > "$RUN/nginx.conf" <<CONF
worker_processes 1;
pid $RUN/nginx.pid;
error_log $RUN/error.log info;
events {}
http {
  access_log $RUN/access.log;
  default_type text/plain;
  http2 on;
  server {
    listen 443 ssl default_server;
    server_name www.shop.example;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_certificate $PKI/www.chain.pem;
    ssl_certificate_key $PKI/www.key;
    root $RUN/www-site;
  }
  server {
    listen 443 ssl;
    server_name blog.shop.example;
    ssl_certificate $PKI/blog.chain.pem;
    ssl_certificate_key $PKI/blog.key;
    root $RUN/blog-site;
  }
}
CONF
service web nginx nginx -c "$RUN/nginx.conf" -g "daemon off;"
echo "Ready. Try: on client curl -v https://www.shop.example/"
