#!/usr/bin/env bash
# Three faults for three addresses.
. "$(dirname "$0")/../lib.sh"
sed -i -e 's#proxy_pass http://10.3.0.20:8000;#proxy_pass http://10.3.0.20:8080;#' \
  -e 's#return 301 http://www.shop.example#return 301 http://old.shop.example#' "$RUN/nginx.conf"
chmod 600 "$RUN/html/list.txt"
systemctl kill -s HUP netlab-nginx
echo "Something is broken now. On client:"
echo "1. curl -i http://www.shop.example/api/orders"
echo "2. curl -L http://old.shop.example/"
echo "3. curl -i http://www.shop.example/list.txt"
