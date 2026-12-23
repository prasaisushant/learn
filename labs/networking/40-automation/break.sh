#!/usr/bin/env bash
# Somebody logs in to r2 by hand, "only for a test". And somebody edits the inventory in a hurry.
. "$(dirname "$0")/../lib.sh"
here=$(cd "$(dirname "$0")" && pwd)
"$here/../cli" r2 -c 'configure terminal' -c 'interface to-r3' -c 'description test, delete me' -c 'ip ospf cost 5000' -c 'end' -c 'write memory' >/dev/null 2>&1
sed 's|10.0.23.2/30|10.0.32.2/30|' "$here/inventory.yml" > "$RUN/inventory.yml"
echo "Something is broken now. The changed inventory is $RUN/inventory.yml:"
echo "on mgmt ansible-playbook -i $RUN/inventory.yml site.yml --check --diff"
