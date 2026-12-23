#!/usr/bin/env bash
# A web server (nginx) in front of a small application.
#   client 10.1.0.10 -- r1 -- 10.2.0.80 web (nginx, port 80) -- 10.3.0.20 app (port 8000)
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need nginx nginx
need curl curl
node client app
router r1
node web
cable client eth0 r1 lan
cable r1 srv web eth0
cable web eth1 app eth0
addr client eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 srv 10.2.0.1/24
addr web eth0 10.2.0.80/24
addr web eth1 10.3.0.1/24
addr app eth0 10.3.0.20/24
gateway client 10.1.0.1
gateway web 10.2.0.1
mkdir -p "$RUN/html" /etc/netns/client
echo "10.2.0.80 www.shop.example old.shop.example" > /etc/netns/client/hosts
echo "<h1>Welcome to the shop</h1>" > "$RUN/html/index.html"
seq 1 2000 | sed 's/^/line /' > "$RUN/html/list.txt"
cat > "$RUN/nginx.conf" <<CONF
worker_processes 1;
pid $RUN/nginx.pid;
error_log $RUN/error.log;
events {}
http {
  access_log $RUN/access.log combined;
  types { text/html html; text/plain txt; }
  gzip on;
  gzip_types text/plain;
  server {
    listen 80 default_server;
    http2 on;
    server_name www.shop.example;
    root $RUN/html;
    location / {
      add_header Cache-Control "max-age=60";
    }
    location /api/ {
      proxy_pass http://10.3.0.20:8000;
      proxy_read_timeout 3s;
      client_max_body_size 1m;
      proxy_set_header Host \$host;
      proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
      proxy_set_header X-Forwarded-Proto \$scheme;
    }
  }
  server {
    listen 80;
    server_name old.shop.example;
    return 301 http://www.shop.example\$request_uri;
  }
}
CONF
chmod 711 "$RUN"
service app app python3 "$(realpath "$(dirname "$0")")/app.py" 8000
service web nginx nginx -c "$RUN/nginx.conf" -g "daemon off;"
echo "Ready. Try: on client curl -v http://www.shop.example/"
