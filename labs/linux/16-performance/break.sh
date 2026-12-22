#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
cat > /usr/local/bin/lab-cache-warm <<'EOF'
#!/bin/bash
while :; do
  dd if=/dev/zero of=/var/tmp/lab-cache bs=4k count=2000 oflag=dsync status=none
done
EOF
cat > /usr/local/bin/lab-poll <<'EOF'
#!/bin/bash
while :; do /usr/bin/true; done
EOF
chmod +x /usr/local/bin/lab-cache-warm /usr/local/bin/lab-poll
systemd-run --quiet --unit=lab-cache-warm --collect /usr/local/bin/lab-cache-warm
systemd-run --quiet --unit=lab-poll --collect /usr/local/bin/lab-poll
echo "Broken. The server is slow, but no single process in top explains it."
