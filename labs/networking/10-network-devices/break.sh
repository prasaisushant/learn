#!/usr/bin/env bash
# Changes the running configuration of the lab in two places.
. "$(dirname "$0")/../lib.sh"
"$(dirname "$0")/../cli" r1 -c "configure terminal" -c "interface lan" -c "shutdown" -c "exit" \
  -c "no ip route 10.10.2.0/24 10.10.12.2" -c "ip route 10.10.2.0/24 10.10.12.3" >/dev/null 2>&1
echo "Something is broken now. Start on pc: on pc curl -m 5 http://10.10.2.10/"
