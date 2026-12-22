#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
ip netns exec router sysctl -qw net.ipv4.ip_forward=0
ip -n server route replace default via 10.10.2.254
systemctl stop lab-net-web
systemd-run --quiet --unit=lab-net-web --collect ip netns exec server \
  python3 -m http.server 80 --bind 127.0.0.1 --directory /srv/lab-net
ip -n client neigh flush all
echo "Broken. client cannot open http://10.10.2.2/"
