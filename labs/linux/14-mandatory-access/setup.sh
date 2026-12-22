#!/usr/bin/env bash
# Installs lab-report, a small script, and an AppArmor profile that limits it.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v aa-complain >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq -o DPkg::Lock::Timeout=300 apparmor-utils >/dev/null
cat > /usr/local/bin/lab-report <<'EOF'
#!/bin/bash
# Usage: lab-report FILE. Prints a file and records the time.
while IFS= read -r line; do echo "$line"; done < "$1"
echo "report $(printf '%(%F %T)T')" >> /var/log/lab-report.log
EOF
chmod 755 /usr/local/bin/lab-report
mkdir -p /srv/lab-report
echo "quarterly numbers" > /srv/lab-report/q1.txt
touch /var/log/lab-report.log
cat > /etc/apparmor.d/lab-report <<'EOF'
abi <abi/4.0>,
include <tunables/global>

profile lab-report /usr/local/bin/lab-report {
  include <abstractions/base>
  include <abstractions/bash>

  /usr/bin/bash ix,
  /usr/local/bin/lab-report r,
  /srv/lab-report/** r,
  /var/log/lab-report.log w,
}
EOF
apparmor_parser -r /etc/apparmor.d/lab-report
echo "Ready. Try: sudo lab-report /srv/lab-report/q1.txt"
