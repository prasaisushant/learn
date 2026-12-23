#!/usr/bin/env bash
# The colleague at office 2 changed something in the evening.
. "$(dirname "$0")/../lib.sh"
f=/etc/netns/gw2/swanctl/swanctl.conf
case ${1:-1} in
  1) sed -i 's|local_ts = 10.2.0.0/24|local_ts = 10.20.0.0/24|' $f ;;
  2) sed -i 's|proposals = aes256gcm16-prfsha384-ecp384|proposals = aes128-sha256-modp2048|' $f ;;
  3) sed -i 's|secret = .*|secret = "another-secret"|' $f ;;
esac
cd "$(dirname "$0")/.."
./swan gw2 --load-all >/dev/null
./swan gw1 --terminate --ike office >/dev/null 2>&1
./swan gw2 --terminate --ike office >/dev/null 2>&1
echo "Something is broken now: on pc1 ping -c 3 10.2.0.10"
