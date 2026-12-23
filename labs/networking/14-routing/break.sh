#!/usr/bin/env bash
# Changes two routes.
. "$(dirname "$0")/../lib.sh"
ip -n r2 route replace 10.2.0.0/24 via 10.0.12.1
ip -n r4 route add 10.1.0.0/28 via 10.2.0.10
echo "Something is broken now. Start on pc: on pc traceroute -n 10.2.0.10"
