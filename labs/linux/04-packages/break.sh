#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
apt-get install -y -qq -o DPkg::Lock::Timeout=300 --allow-downgrades hello-lab=1.0 >/dev/null 2>&1
apt-mark hold hello-lab >/dev/null
cat > /etc/apt/preferences.d/99-lab <<'EOF'
Package: hello-lab
Pin: version 1.*
Pin-Priority: 1001
EOF
cat > /etc/apt/sources.list.d/tools.sources <<'EOF'
Types: deb
URIs: file:/srv/tools-repo
Suites: ./
Trusted: yes
Languages: none
EOF
echo "Broken. hello-lab must be upgraded to 2.0, and 'apt update' must finish without errors."
