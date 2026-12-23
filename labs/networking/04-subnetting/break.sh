#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
ip -n wifi addr flush dev eth0
addr wifi eth0 10.20.0.140/25
ip -n wifi route replace default via 10.20.0.129
ip -n r1 route replace 10.20.0.192/29 via 10.20.0.210
ip -n r1 route del 10.20.0.192/28
echo "Broken. Nobody reaches the server 10.20.0.200."
