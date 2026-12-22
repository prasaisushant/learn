#!/usr/bin/env bash
# Prepares three small programs in ~/lab-proc: a CPU user, a sleeper and a zombie maker.
set -euo pipefail
d="$HOME/lab-proc"; mkdir -p "$d"
cat > "$d/busy.py" <<'EOF'
while True:
    pass
EOF
cat > "$d/zombie.py" <<'EOF'
# Starts children that exit at once, and never collects their exit status.
import os, sys, time
for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    if os.fork() == 0:
        os._exit(7)
time.sleep(86400)
EOF
echo "Lab ready in $d"
