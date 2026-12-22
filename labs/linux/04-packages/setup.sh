#!/usr/bin/env bash
# Builds a tiny package, hello-lab, in two versions and serves them from a local repository.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
repo=/srv/lab-repo
mkdir -p "$repo"
for v in 1.0 2.0; do
  b=$(mktemp -d)
  chmod 755 "$b"
  mkdir -p "$b/DEBIAN" "$b/usr/bin" "$b/etc"
  printf 'Package: hello-lab\nVersion: %s\nArchitecture: all\nMaintainer: Lab <lab@example.com>\nDescription: Example package for the lab\n' "$v" > "$b/DEBIAN/control"
  echo /etc/hello-lab.conf > "$b/DEBIAN/conffiles"
  printf 'greeting=hello from %s\n' "$v" > "$b/etc/hello-lab.conf"
  printf '#!/bin/sh\n. /etc/hello-lab.conf 2>/dev/null\necho "hello-lab %s"\n' "$v" > "$b/usr/bin/hello-lab"
  chmod 755 "$b/usr/bin/hello-lab"
  dpkg-deb --build --root-owner-group "$b" "$repo/hello-lab_${v}_all.deb" >/dev/null
  rm -rf "$b"
done
cd "$repo"
: > Packages
for f in *.deb; do
  dpkg-deb -f "$f" >> Packages
  printf 'Filename: ./%s\nSize: %s\nSHA256: %s\n\n' "$f" "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d" " -f1)" >> Packages
done
cat > /etc/apt/sources.list.d/lab.sources <<'EOF'
Types: deb
URIs: file:/srv/lab-repo
Suites: ./
Trusted: yes
Languages: none
EOF
apt-get update -qq
echo "Local repository ready with hello-lab 1.0 and 2.0"
