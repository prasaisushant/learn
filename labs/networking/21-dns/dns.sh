# Shared by the labs 21 and 22: builds the network, the zones and the servers.
network() {
  switch sw1
  local n i=0 ip
  node client resolver root tld ns1 ns2 web
  for n in client:10 resolver:53 root:1 tld:2 ns1:3 ns2:4 web:80; do
    i=$((i + 1))
    ip=${n#*:}; n=${n%:*}
    cable "$n" eth0 sw1 "port$i"
    addr "$n" eth0 "10.0.0.$ip/24"
  done
  nameserver client 10.0.0.53
}

# bind_dir NODE: directory that this node sees as /etc/bind
bind_dir() { echo "/etc/netns/$1/bind"; }

options() {
  local d
  d=$(bind_dir "$1")
  install -d -g bind -m 2775 "$d"
  cat > "$d/named.conf" <<CONF
options {
  directory "/etc/bind";
  recursion no;
  listen-on { any; };
  listen-on-v6 { none; };
  allow-transfer { none; };
  dnssec-validation no;
  pid-file none;
  session-keyfile none;
};
controls { };
CONF
}

zones() {
  options root
  cat >> "$(bind_dir root)/named.conf" <<'CONF'
zone "." { type primary; file "/etc/bind/db.root"; };
CONF
  cat > "$(bind_dir root)/db.root" <<'ZONE'
$TTL 86400
.                 IN SOA a.root. admin.root. 1 7200 900 1209600 86400
.                 IN NS  a.root.
a.root.           IN A   10.0.0.1
example.          IN NS  ns.nic.example.
ns.nic.example.   IN A   10.0.0.2
ZONE
  options tld
  cat >> "$(bind_dir tld)/named.conf" <<'CONF'
zone "example" { type primary; file "/etc/bind/db.example"; };
CONF
  cat > "$(bind_dir tld)/db.example" <<'ZONE'
$TTL 3600
@         IN SOA ns.nic.example. admin.nic.example. 1 7200 900 1209600 300
@         IN NS  ns.nic.example.
ns.nic    IN A   10.0.0.2
shop      IN NS  ns1.shop
shop      IN NS  ns2.shop
ns1.shop  IN A   10.0.0.3
ns2.shop  IN A   10.0.0.4
ZONE
  options ns1
  cat >> "$(bind_dir ns1)/named.conf" <<'CONF'
zone "shop.example" {
  type primary;
  file "/etc/bind/db.shop.example";
  allow-transfer { 10.0.0.4; };
  also-notify { 10.0.0.4; };
};
CONF
  cat > "$(bind_dir ns1)/db.shop.example" <<'ZONE'
$TTL 300
@       IN SOA   ns1.shop.example. admin.shop.example. (
                 2026122301 ; serial
                 3600       ; refresh
                 600        ; retry
                 1209600    ; expire
                 60 )       ; negative cache
@       IN NS    ns1
@       IN NS    ns2
@       IN A     10.0.0.80
@       IN MX    10 mail
@       IN TXT   "v=spf1 ip4:10.0.0.25 -all"
@       IN CAA   0 issue "letsencrypt.org"
ns1     IN A     10.0.0.3
ns2     IN A     10.0.0.4
www     IN CNAME shop.example.
web1    IN A     10.0.0.80
web1    IN AAAA  2001:db8::80
mail    IN A     10.0.0.25
api     IN A     10.0.0.81
api     IN A     10.0.0.82
_ldap._tcp IN SRV 10 60 389 web1
ZONE
  options ns2
  cat >> "$(bind_dir ns2)/named.conf" <<'CONF'
zone "shop.example" { type secondary; primaries { 10.0.0.3; }; file "/etc/bind/db.shop.example.copy"; masterfile-format text; };
CONF
}

bind_start() { service "$1" "named-$1" named -g -u bind -c /etc/bind/named.conf; }

resolver_conf() {
  install -d /etc/netns/resolver/unbound
  cat > /etc/netns/resolver/unbound/unbound.conf <<'CONF'
server:
  interface: 0.0.0.0
  access-control: 10.0.0.0/8 allow
  do-ip6: no
  chroot: ""
  username: "unbound"
  use-syslog: no
  logfile: ""
  module-config: "iterator"
  root-hints: "/etc/unbound/root.hints"
  local-zone: "example." nodefault
  qname-minimisation: no
remote-control:
  control-enable: no
CONF
  cat > /etc/netns/resolver/unbound/root.hints <<'ZONE'
.        3600000 NS a.root.
a.root.  3600000 A  10.0.0.1
ZONE
}

resolver_start() {
  resolver_conf
  service resolver unbound unbound -d -c /etc/unbound/unbound.conf
}
