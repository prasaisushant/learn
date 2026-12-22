#!/usr/bin/env bash
set -euo pipefail
tmux kill-session -t lab-web 2>/dev/null || true
rm -rf "${HOME:?}/lab-term"
echo "Removed ~/lab-term"
