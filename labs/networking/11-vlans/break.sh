#!/usr/bin/env bash
# Two faults in the VLAN configuration.
. "$(dirname "$0")/../lib.sh"
bridge -n sw2 vlan del vid 20 dev trunk
bridge -n sw2 vlan del vid 10 dev port1
bridge -n sw2 vlan add vid 20 dev port1 pvid untagged
echo "Something is broken now. Start on staff2 and on guest2."
