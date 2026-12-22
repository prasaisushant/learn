#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/lab-term"
[ -d "$lab" ] || { echo "Run setup.sh first" >&2; exit 1; }
tmux kill-session -t lab-web 2>/dev/null || true
for i in $(seq 200); do echo "line $i: Hello Wrold"; done > "$lab/www/index.html"
tmux new-session -d -s lab-web "bash --norc -i"
sleep 1
tmux send-keys -t lab-web "cd ~/lab-term/www && python3 -m http.server 8066 --bind 127.0.0.1" Enter
sleep 3
tmux send-keys -t lab-web C-z
echo "Broken. Try: curl --max-time 5 http://127.0.0.1:8066/"
