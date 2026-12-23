#!/usr/bin/env bash
# Two faults in the OSPF configuration.
. "$(dirname "$0")/../lib.sh"
cli="$(dirname "$0")/../cli"
"$cli" r2 -c "configure terminal" -c "interface to-r4" -c "ip ospf hello-interval 5" >/dev/null 2>&1
"$cli" r3 -c "configure terminal" -c "interface to-r4" -c "ip ospf area 1" >/dev/null 2>&1 || true
"$cli" r3 -c "configure terminal" -c "interface to-r4" -c "no ip ospf area" -c "ip ospf area 1" >/dev/null 2>&1
echo "Something is broken now. Wait 40 seconds. Then start on pc: on pc curl -m 5 http://10.2.0.10/"
