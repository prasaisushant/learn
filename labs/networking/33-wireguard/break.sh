#!/usr/bin/env bash
# Two changes, as they happen in real life.
. "$(dirname "$0")/../lib.sh"
umask 077
# 1. "The laptop was reinstalled."
key=$(wg genkey)
sed -i "s|^PrivateKey = .*|PrivateKey = $key|" /etc/netns/laptop/wireguard/wg0.conf
# 2. "I made the list for the branch shorter, the /24 looked too big."
sed -i 's|AllowedIPs = 10.99.0.3/32, 10.6.0.0/24|AllowedIPs = 10.99.0.3/32|' /etc/netns/gw/wireguard/wg0.conf
for n in laptop gw; do
  ip netns exec $n wg-quick down wg0 2>/dev/null
  ip netns exec $n wg-quick up wg0 2>/dev/null
done
echo "Something is broken now."
echo "1. on laptop curl -m 3 http://10.5.0.10/   (laptop to the office)"
echo "2. on files curl -m 3 http://10.6.0.10/    (office to the branch)"
