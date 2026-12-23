#!/usr/bin/env bash
# Two faults, after somebody "made TLS more secure".
. "$(dirname "$0")/../lib.sh"
sed -i -e 's/TLSv1.2 TLSv1.3/TLSv1.3/' -e 's/blog.chain.pem/www.chain.pem/' -e 's/blog.key/www.key/' "$RUN/nginx.conf"
systemctl kill -s HUP netlab-nginx
echo "Something is broken now. On client:"
echo "1. curl https://blog.shop.example/"
echo "2. The old cash register can only speak TLS 1.2: curl --tls-max 1.2 https://www.shop.example/"
