#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
s="ip netns exec server"
$s iptables -F; $s iptables -t nat -F
$s nft delete table inet guard 2>/dev/null || true
$s iptables -P INPUT DROP
$s iptables -A INPUT -p icmp -j ACCEPT
$s iptables -A INPUT -s 10.20.0.0/24 -p tcp -j REJECT --reject-with tcp-reset
$s iptables -A INPUT -p tcp --dport 80 -j ACCEPT
$s nft -f - <<'EOF'
table inet guard {
  chain input {
    type filter hook input priority 10; policy accept;
    tcp dport 80 counter drop
  }
}
EOF
echo "Broken. client can ping 10.20.0.1 but cannot open http://10.20.0.1/"
