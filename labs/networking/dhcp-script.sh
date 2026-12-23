#!/bin/sh
# udhcpc calls this script and passes the settings from the DHCP server as variables.
case "$1" in
  deconfig)
    ip addr flush dev "$interface"
    ip link set "$interface" up
    ;;
  bound | renew)
    ip addr replace "$ip/$mask" dev "$interface"
    [ -n "$router" ] && ip route replace default via "${router%% *}" dev "$interface"
    if [ -n "$dns" ]; then
      mkdir -p "/etc/netns/$NODE"
      for server in $dns; do echo "nameserver $server"; done > "/etc/netns/$NODE/resolv.conf"
    fi
    echo "address:     $ip/$mask"
    echo "gateway:     ${router:-none}"
    echo "dns servers: ${dns:-none}"
    echo "server:      $serverid"
    echo "lease time:  $lease seconds"
    ;;
esac
