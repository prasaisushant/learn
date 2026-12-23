#!/usr/bin/env bash
# Two faults: one in the ring, one in the bundle.
. "$(dirname "$0")/../lib.sh"
ip -n sw3 link set br0 type bridge priority 0
ip -n sw3 link set lag2 nomaster
ip -n sw3 link set lag2 up
echo "Something is broken now. The connection still works, but look at the tree and at the bundle."
