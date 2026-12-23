# A small certificate authority (CA) for the labs. Loaded by the labs that need TLS.
# root CA -> intermediate CA -> certificates of the servers and users
PKI=$RUN/pki

new_key() { openssl genpkey -quiet -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out "$1"; }

# pki_init             make the root and the intermediate CA
pki_init() {
  need openssl openssl
  mkdir -p "$PKI"
  new_key "$PKI/root.key"
  openssl req -x509 -new -key "$PKI/root.key" -subj "/O=Lab/CN=Lab Root CA" -days 3650 \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$PKI/root.pem"
  new_key "$PKI/inter.key"
  openssl req -new -key "$PKI/inter.key" -subj "/O=Lab/CN=Lab Intermediate CA" -out "$PKI/inter.csr"
  openssl x509 -req -in "$PKI/inter.csr" -CA "$PKI/root.pem" -CAkey "$PKI/root.key" -days 1825 -out "$PKI/inter.pem" \
    -extfile <(printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n') 2>/dev/null
}

# issue FILE NAME ALTNAMES [USE] [OPTIONS...]   USE is serverAuth (default) or clientAuth
# Writes FILE.key, FILE.pem and FILE.chain.pem (certificate plus intermediate CA)
issue() {
  local file=$PKI/$1 name=$2 alt=$3 use=${4:-serverAuth}
  shift; shift; shift; if [ $# -gt 0 ]; then shift; fi
  [ $# -gt 0 ] || set -- -days 90
  new_key "$file.key"
  openssl req -new -key "$file.key" -subj "/CN=$name" -out "$file.csr"
  openssl x509 -req -in "$file.csr" -CA "$PKI/inter.pem" -CAkey "$PKI/inter.key" "$@" -out "$file.pem" \
    -extfile <(printf 'subjectAltName=%s\nextendedKeyUsage=%s\nkeyUsage=critical,digitalSignature\nbasicConstraints=critical,CA:FALSE\nauthorityKeyIdentifier=keyid\n' "$alt" "$use") 2>/dev/null
  cat "$file.pem" "$PKI/inter.pem" > "$file.chain.pem"
}

# trust NODE           this node trusts the root CA of the lab, and nobody else
trust() {
  local d=/etc/netns/$1/ssl
  mkdir -p "$d/certs"
  cp /etc/ssl/openssl.cnf "$d/"
  cp "$PKI/root.pem" "$d/certs/ca-certificates.crt"
  cp "$PKI/root.pem" "$d/certs/lab-root.pem"
  openssl rehash "$d/certs" 2>/dev/null
}
