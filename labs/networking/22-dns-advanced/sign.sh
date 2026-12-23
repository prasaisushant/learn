# Shared by setup.sh and break.sh: makes keys and signs the three zones.
# key_pair NODE ZONE: one key signing key (KSK) and one zone signing key (ZSK)
key_pair() {
  local d; d=$(bind_dir "$1")
  dnssec-keygen -q -K "$d" -a ECDSAP256SHA256 -f KSK "$2" >/dev/null
  dnssec-keygen -q -K "$d" -a ECDSAP256SHA256 "$2" >/dev/null
}

# sign NODE ZONE FILE [END]: signs the file. END is the end of the signatures.
sign() {
  local d; d=$(bind_dir "$1")
  dnssec-signzone -q -P -S -K "$d" -d "$d" -o "$2" -s now-2h -e "${4:-now+30d}" -f "$d/$3.signed" "$d/$3" >/dev/null
  chown -R bind "$d"
}

sign_all() {
  key_pair ns1 shop.example
  sign ns1 shop.example db.shop.example
  cat "$(bind_dir ns1)/dsset-shop.example." >> "$(bind_dir tld)/db.example"
  key_pair tld example
  sign tld example db.example
  cat "$(bind_dir tld)/dsset-example." >> "$(bind_dir root)/db.root"
  key_pair root .
  sign root . db.root
  install -d /etc/netns/resolver/unbound
  cp "$(bind_dir root)/dsset-." /etc/netns/resolver/unbound/root.key
  sed -i 's#db.root"#db.root.signed"#' "$(bind_dir root)/named.conf"
  sed -i 's#db.example"#db.example.signed"#' "$(bind_dir tld)/named.conf"
  sed -i 's#db.shop.example"#db.shop.example.signed"#' "$(bind_dir ns1)/named.conf"
}
