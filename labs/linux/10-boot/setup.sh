#!/usr/bin/env bash
# Shows the GRUB menu for 15 seconds, on the screen and on the serial console.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
cat > /etc/default/grub.d/99-lab.cfg <<'EOF'
GRUB_TIMEOUT_STYLE=menu
GRUB_TIMEOUT=15
GRUB_RECORDFAIL_TIMEOUT=15
GRUB_TERMINAL="console serial"
GRUB_SERIAL_COMMAND="serial --unit=0 --speed=115200"
EOF
update-grub 2>/dev/null
echo "Ready. The GRUB menu now appears at each boot."
