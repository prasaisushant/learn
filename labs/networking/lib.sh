#!/usr/bin/env bash
# Small helpers for the networking labs. Every lab script loads this file.
# A "node" is a network namespace: a separate network inside this one machine.
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
RUN=/run/netlab
mkdir -p "$RUN"

# Stop if another lab is still running, because names could collide.
start_lab() {
  if [ -s "$RUN/nodes" ]; then
    echo "Another lab is still running. First run its teardown.sh with sudo." >&2
    exit 1
  fi
}

# node NAME...        create separate machines
# IPv6 is off to keep the output short. Set IPV6=1 before the first node to use it.
node() {
  local n
  for n in "$@"; do
    ip netns add "$n"
    echo "$n" >> "$RUN/nodes"
    ip -n "$n" link set lo up
    if [ "${IPV6:-0}" = 1 ]; then
      ip netns exec "$n" sysctl -qw net.ipv6.conf.default.accept_dad=0
    else
      ip netns exec "$n" sysctl -qw net.ipv6.conf.all.disable_ipv6=1 net.ipv6.conf.default.disable_ipv6=1
    fi
  done
}

# router NAME...      create machines that pass packets on
router() {
  local n
  node "$@"
  for n in "$@"; do
    ip netns exec "$n" sysctl -qw net.ipv4.ip_forward=1
    if [ "${IPV6:-0}" = 1 ]; then ip netns exec "$n" sysctl -qw net.ipv6.conf.all.forwarding=1; fi
  done
}

# switch NAME...      create a machine with a bridge br0, which works like a switch
switch() {
  local n
  node "$@"
  for n in "$@"; do
    ip -n "$n" link add br0 type bridge
    ip -n "$n" link set br0 up
  done
}

# cable A IFA B IFB   connect two nodes. A port of a switch is plugged into br0.
# The MAC addresses are numbered in the order of the cables: 02:00:00:00:00:01, 02, 03...
MACS=0
next_mac() { MACS=$((MACS + 1)); printf -v MAC '02:00:00:00:00:%02x' "$MACS"; }
cable() {
  local a=$1 ia=$2 b=$3 ib=$4 n i ma mb
  next_mac; ma=$MAC
  next_mac; mb=$MAC
  ip link add "$ia" address "$ma" netns "$a" type veth peer name "$ib" address "$mb" netns "$b"
  for n in "$a $ia" "$b $ib"; do
    set -- $n
    i=$2; n=$1
    if ip -n "$n" link show br0 >/dev/null 2>&1; then ip -n "$n" link set "$i" master br0; fi
    ip -n "$n" link set "$i" up
  done
}

# addr NODE IF ADDRESS...
addr() {
  local n=$1 i=$2 a
  shift 2
  for a in "$@"; do ip -n "$n" addr add "$a" dev "$i"; done
}

# gateway NODE ADDRESS
gateway() { ip -n "$1" route replace default via "$2"; }

# service NODE NAME COMMAND...   run a program in the background on a node
service() {
  local n=$1 name=$2
  shift 2
  systemd-run --quiet --collect --unit="netlab-$name" ip netns exec "$n" "$@"
}

# web NODE [PORT] [ADDRESS]      a small web server that says who it is
web() {
  local n=$1 port=${2:-80} bind=${3:-::}
  mkdir -p "$RUN/www/$n"
  echo "hello from $n" > "$RUN/www/$n/index.html"
  service "$n" "web-$n-$port" python3 -m http.server "$port" --bind "$bind" --directory "$RUN/www/$n"
  for _ in $(seq 50); do
    ip netns exec "$n" ss -tlnH "sport = :$port" | grep -q . && return
    sleep 0.1
  done
}

# nameserver NODE ADDRESS       tell a node its DNS server
nameserver() {
  mkdir -p "/etc/netns/$1"
  echo "nameserver $2" > "/etc/netns/$1/resolv.conf"
}

# need COMMAND PACKAGE           stop with a clear message if a program is missing
need() {
  command -v "$1" >/dev/null || { echo "Missing: $1. Install it with: sudo apt install $2" >&2; exit 1; }
}

# frr NODE "DAEMON..."           start the routing program FRR on a node. Its configuration comes from stdin.
# Afterwards, "sudo ./cli NODE" opens the command line of this router.
# Each node gets its own /etc/frr (through /etc/netns/NODE) and its own /run/frr.
frr() {
  local n=$1 daemons="mgmtd zebra staticd ${2:-}" d
  need vtysh frr
  install -d -o frr -g frr "$RUN/frr/$n" "/etc/netns/$n/frr"
  cat > "/etc/netns/$n/frr/frr.conf"
  echo "service integrated-vtysh-config" > "/etc/netns/$n/frr/vtysh.conf"
  chown -R frr:frr "/etc/netns/$n/frr"
  for d in $daemons; do
    systemd-run --quiet --collect --unit="netlab-$n-$d" --property="BindPaths=$RUN/frr/$n:/run/frr" \
      ip netns exec "$n" "/usr/lib/frr/$d" --log syslog
    [ "$d" = mgmtd ] && sleep 0.3
  done
  for d in $daemons; do
    for _ in $(seq 50); do [ -S "$RUN/frr/$n/$d.vty" ] && break; sleep 0.2; done
  done
  "$(dirname "${BASH_SOURCE[0]}")/cli" "$n" -b >/dev/null 2>&1
}

# stop_lab                       remove everything the labs created
stop_lab() {
  local n
  systemctl stop 'netlab-*' 2>/dev/null
  if [ -f "$RUN/nodes" ]; then
    while read -r n; do
      ip netns pids "$n" 2>/dev/null | xargs -r kill 2>/dev/null
      ip netns del "$n" 2>/dev/null
      rm -rf "/etc/netns/$n"
    done < "$RUN/nodes"
  fi
  rm -rf "$RUN"
  echo "The lab is removed."
}

# ipsec NODE                     start strongSwan on a node. The connections come from stdin (swanctl.conf).
# Afterwards, "sudo ./swan NODE ARGUMENTS" is the command swanctl of this node.
ipsec() {
  local n=$1
  need charon-systemd charon-systemd
  need swanctl strongswan-swanctl
  mkdir -p "$RUN/ipsec/$n" "/etc/netns/$n/swanctl"
  (cd "/etc/netns/$n/swanctl" && mkdir -p x509 x509ca x509ocsp x509aa x509ac x509crl pubkey private rsa ecdsa pkcs8 pkcs12)
  cat > "/etc/netns/$n/swanctl/swanctl.conf"
  chmod 600 "/etc/netns/$n/swanctl/swanctl.conf"
  service "$n" "ipsec-$n" sh -c "mount --bind $RUN/ipsec/$n /run && exec charon-systemd"
  for _ in $(seq 50); do [ -S "$RUN/ipsec/$n/charon.vici" ] && break; sleep 0.2; done
  "$(dirname "${BASH_SOURCE[0]}")/swan" "$n" --load-all >/dev/null
}
