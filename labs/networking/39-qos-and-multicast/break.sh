#!/usr/bin/env bash
. "$(dirname "$0")/../lib.sh"
"$(dirname "$0")/qos.sh" >/dev/null
# "The backup is so important, mark it too."
ip netns exec backup nft 'table ip marking { chain out { type filter hook output priority mangle; ip dscp set ef; }; }'
service backup backup iperf3 -c 10.2.0.10 -t 3600
sleep 2
echo "Something is broken now. The voice queue exists, but: on phone ping -c 10 -i 0.2 10.2.0.10"
