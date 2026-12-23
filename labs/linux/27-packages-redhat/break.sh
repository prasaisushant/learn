#!/usr/bin/env bash
# Break-fix scenario. Run it inside the container. Do not read this file before you have solved it.
set -euo pipefail
[ -e /etc/yum.repos.d/amazonlinux.repo ] || { echo "Run this inside the lab container" >&2; exit 1; }
rpm -q tree >/dev/null || dnf -y -q install tree
cat > /etc/yum.repos.d/lab-tools.repo <<'EOF'
[lab-tools]
name=Lab tools
baseurl=https://packages.example.com/tools/
enabled=1
gpgcheck=1
skip_if_unavailable=0
EOF
echo 'exclude=zip*' >> /etc/dnf/dnf.conf
printf '#!/bin/bash\necho "tree: 0 directories"\n' > /usr/bin/tree
echo "Broken. dnf install zip fails, and tree gives a wrong answer."
