#!/usr/bin/env bash
# A client, a mail server for shop.example, a file server (FTP, TFTP) and DNS.
#   client 10.5.0.10, dns 10.5.0.53, mail 10.5.0.25, files 10.5.0.21, all on sw1
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need dnsmasq dnsmasq-base
need dig bind9-dnsutils
need swaks swaks
need curl curl
perl -MNet::DNS -e 1 2>/dev/null || { echo "Missing: Net::DNS. Install it with: sudo apt install libnet-dns-perl" >&2; exit 1; }
python3 -c 'import pyftpdlib' 2>/dev/null || { echo "Missing: pyftpdlib. Install it with: sudo apt install python3-pyftpdlib" >&2; exit 1; }
node client dns mail files
switch sw1
cable client eth0 sw1 port1
cable dns eth0 sw1 port2
cable mail eth0 sw1 port3
cable files eth0 sw1 port4
addr client eth0 10.5.0.10/24
addr dns eth0 10.5.0.53/24
addr mail eth0 10.5.0.25/24
addr files eth0 10.5.0.21/24
for n in client mail files; do nameserver $n 10.5.0.53; done
cat > "$RUN/dns.conf" <<'CONF'
no-resolv
no-hosts
address=/mail.shop.example/10.5.0.25
address=/files.shop.example/10.5.0.21
mx-host=shop.example,mail.shop.example,10
txt-record=shop.example,"v=spf1 ip4:10.5.0.25 -all"
txt-record=_dmarc.shop.example,"v=DMARC1; p=reject; rua=mailto:dmarc@shop.example"
CONF
service dns dns dnsmasq --keep-in-foreground --conf-file="$RUN/dns.conf"
service mail mail python3 "$(realpath "$(dirname "$0")")/mailserver.py" shop.example anna ben
mkdir -p "$RUN/files"
echo "configuration of switch 7" > "$RUN/files/sw7.cfg"
chmod -R a+rwX "$RUN/files"
service files ftp python3 -m pyftpdlib -p 21 -d "$RUN/files" -r 40000-40010
service files tftp dnsmasq --keep-in-foreground --conf-file=/dev/null --port=0 --enable-tftp --tftp-root="$RUN/files"
echo "Ready. Try: on client swaks --to anna@shop.example --from me@elsewhere.example"
