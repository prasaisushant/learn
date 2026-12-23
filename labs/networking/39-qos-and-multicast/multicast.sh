#!/usr/bin/env bash
# Pass the group 239.1.1.1 from the sender (phone) to the network of the TVs. Run setup.sh first.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
for n in r1 r2; do
  mkdir -p "$RUN/smc-$n"
  if [ $n = r1 ]; then in=lan out=wan src=10.1.0.10; else in=wan out=lan src=10.1.0.10; fi
  printf 'mroute from %s source %s group 239.1.1.1 to %s\n' $in $src $out > "$RUN/smc-$n/smcroute.conf"
  printf 'phyint %s enable\nphyint %s enable\n' $in $out | cat - "$RUN/smc-$n/smcroute.conf" > "$RUN/smc-$n/c" && mv "$RUN/smc-$n/c" "$RUN/smc-$n/smcroute.conf"
  service $n smc-$n smcrouted -n -N -f "$RUN/smc-$n/smcroute.conf" -P "$RUN/smc-$n/pid" -u "$RUN/smc-$n/sock"
done
service tv1 tv1 socat -u UDP4-RECV:5000,ip-add-membership=239.1.1.1:eth0,reuseaddr "OPEN:$RUN/tv1.txt,creat,append"
service phone tvsender sh -c 'i=0; while :; do i=$((i+1)); echo "picture $i"; sleep 1; done | socat -u - UDP4-DATAGRAM:239.1.1.1:5000,ip-multicast-ttl=8,ip-multicast-if=10.1.0.10'
sleep 3
echo "Ready. Try: tail -3 $RUN/tv1.txt"
