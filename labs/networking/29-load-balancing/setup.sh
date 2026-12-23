#!/usr/bin/env bash
# A load balancer (HAProxy) in front of three web servers and two API servers.
#   client 10.1.0.10 -- 10.1.0.80 lb 10.2.0.1 -- sw1 -- web1 .11, web2 .12, web3 .13, api1 .21, api2 .22
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need haproxy haproxy
need curl curl
need socat socat
here=$(realpath "$(dirname "$0")")
node client web1 web2 web3 api1 api2
router lb
switch sw1
cable client eth0 lb front
cable lb back sw1 port1
addr client eth0 10.1.0.10/24
addr lb front 10.1.0.80/24
addr lb back 10.2.0.1/24
p=1
for n in web1:11 web2:12 web3:13 api1:21 api2:22; do
  p=$((p + 1))
  cable "${n%:*}" eth0 sw1 "port$p"
  addr "${n%:*}" eth0 "10.2.0.${n#*:}/24"
  gateway "${n%:*}" 10.2.0.1
  service "${n%:*}" "${n%:*}" python3 "$here/server.py" "${n%:*}" 8000
done
cat > "$RUN/haproxy.cfg" <<CONF
global
  stats socket $RUN/haproxy.sock mode 600 level admin
  log stdout format raw local0

defaults
  mode http
  log global
  option httplog
  timeout connect 2s
  timeout client 30s
  timeout server 10s

frontend shop
  bind 10.1.0.80:80
  option forwardfor
  use_backend api if { path_beg /api/ }
  default_backend web

backend web
  balance roundrobin
  option httpchk GET /health
  default-server check inter 1s fall 2 rise 2
  server web1 10.2.0.11:8000
  server web2 10.2.0.12:8000
  server web3 10.2.0.13:8000

backend api
  balance leastconn
  http-request replace-path /api(/.*) \\1
  option httpchk GET /health
  default-server check inter 1s fall 2 rise 2
  server api1 10.2.0.21:8000
  server api2 10.2.0.22:8000

# Layer 4: only TCP, without a look at HTTP
listen tcp-example
  mode tcp
  option tcplog
  bind 10.1.0.80:8080
  balance source
  server web1 10.2.0.11:8000 check
  server web2 10.2.0.12:8000 check
CONF
service lb haproxy haproxy -W -db -f "$RUN/haproxy.cfg"
echo "Ready. Try: on client curl http://10.1.0.80/   (several times)"
