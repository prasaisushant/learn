#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
ip -n r2 route del 10.1.0.0/24
systemctl stop netlab-web-server-80
web server 80 127.0.0.1
echo "Broken. The client cannot open http://10.2.0.2/"
