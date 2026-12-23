#!/usr/bin/env bash
# Start an OpenVPN server on gw1 and a client on the laptop. Run setup.sh first.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
. "$(dirname "$0")/../pki.sh"
need openvpn openvpn
pki_init
issue vpn vpn.shop.example DNS:vpn.shop.example serverAuth
issue anna anna DNS:anna clientAuth
D=$RUN/openvpn
mkdir -p "$D"
cat > "$D/server.conf" <<C
port 1194
proto udp
dev tun0
topology subnet
server 10.98.0.0 255.255.255.0
push "route 10.1.0.0 255.255.255.0"
ca $PKI/root.pem
cert $PKI/vpn.chain.pem
key $PKI/vpn.key
dh none
remote-cert-tls client
data-ciphers AES-256-GCM:CHACHA20-POLY1305
keepalive 10 60
status $D/status.log 5
C
cat > "$D/client.conf" <<C
client
dev tun0
proto udp
remote 203.0.113.1 1194
nobind
ca $PKI/root.pem
cert $PKI/anna.chain.pem
key $PKI/anna.key
remote-cert-tls server
verify-x509-name vpn.shop.example name
data-ciphers AES-256-GCM:CHACHA20-POLY1305
C
service gw1 openvpn-server openvpn --config "$D/server.conf"
sleep 1
service laptop openvpn-client openvpn --config "$D/client.conf"
for _ in $(seq 50); do ip -n laptop addr show tun0 2>/dev/null | grep -q inet && break; sleep 0.2; done
echo "Ready. Try: on laptop curl http://10.1.0.10/"
