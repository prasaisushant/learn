#!/usr/bin/env bash
# A management computer, three routers with SSH, and a small REST API as the list of devices.
#   mgmt 10.9.0.5 -- sw1 -- r1 10.9.0.11, r2 10.9.0.12, r3 10.9.0.13 (interface "mgmt0")
#   r1 -- 10.0.12.0/30 -- r2 -- 10.0.23.0/30 -- r3
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need ansible-playbook ansible-core
need jq jq
here=$(cd "$(dirname "$0")" && pwd)
node mgmt
switch sw1
router r1 r2 r3
cable mgmt eth0 sw1 port1
cable r1 mgmt0 sw1 port2
cable r2 mgmt0 sw1 port3
cable r3 mgmt0 sw1 port4
cable r1 to-r2 r2 to-r1
cable r2 to-r3 r3 to-r2
addr mgmt eth0 10.9.0.5/24
mkdir -p "$RUN/ssh" /run/sshd
ssh-keygen -q -t ed25519 -N '' -f "$RUN/ssh/key"
chmod 755 "$RUN/ssh"
for i in 1 2 3; do
  n=r$i
  addr $n mgmt0 10.9.0.1$i/24
  ip -n $n link set lo up
  frr $n ospfd <<C
hostname $n
C
  systemd-run --quiet --collect --unit="netlab-ssh-$n" --property="BindPaths=$RUN/frr/$n:/run/frr" \
    ip netns exec $n /usr/sbin/sshd -D -e -o ListenAddress=10.9.0.1$i -o AuthorizedKeysFile="$RUN/ssh/key.pub" \
    -o PermitRootLogin=prohibit-password -o PasswordAuthentication=no -o UsePAM=no -o PidFile=none
done
service mgmt api python3 "$here/api.py" 10.9.0.5 8000
# Wait until the API answers
for _ in $(seq 20); do
  ip netns exec mgmt curl -s -m 1 -o /dev/null http://10.9.0.5:8000/api/devices && break
  sleep 0.5
done
echo "Ready. Try: on mgmt curl -s http://10.9.0.5:8000/api/devices | jq"
