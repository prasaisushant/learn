#!/usr/bin/env bash
# Creates a worker in ~/lab-signals that shuts down cleanly on SIGTERM.
set -euo pipefail
d="$HOME/lab-signals"; mkdir -p "$d"
cat > "$d/worker.sh" <<'EOF'
#!/usr/bin/env bash
# Reloads on HUP, shuts down cleanly on TERM and INT.
trap 'echo "HUP: reloading configuration"' HUP
trap 'echo "TERM: finishing current job"; sleep 1; echo "clean exit"; exit 0' TERM INT
echo "worker started, PID $$"
while true; do
  sleep 1 &
  wait $!
done
EOF
cat > "$d/stubborn.sh" <<'EOF'
#!/usr/bin/env bash
trap '' TERM
echo "stubborn started, PID $$"
while true; do sleep 1; done
EOF
chmod +x "$d"/*.sh
echo "Lab ready in $d"
