#!/usr/bin/env bash
# Checks the demo lab of the lesson "Remote repositories".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/remote-lab}"
cd "$lab/you" 2>/dev/null || { echo "No directory $lab/you. Clone the server first."; exit 1; }
server() { git --git-dir="$lab/server.git" "$@"; }
both() { server show main:hours.txt && grep -qx 'Coffee 3.70' <(server show main:menu.txt); }
line() { [ "$(server rev-list --merges --count main)" -eq 0 ] && both; }
terrace() { server show terrace:terrace.txt; }
upstream() { [ "$(git rev-parse --abbrev-ref 'terrace@{upstream}')" = origin/terrace ]; }
gone() { ! server rev-parse --verify -q refs/heads/old-idea && ! git rev-parse --verify -q refs/remotes/origin/old-idea; }
same() { [ "$(git rev-parse main)" = "$(server rev-parse main)" ]; }
check "the server has Lena's hours and your coffee price on main" both
check "main on the server is a straight line" line
check "the branch terrace is on the server" terrace
check "your terrace follows origin/terrace" upstream
check "old-idea is gone, on the server and in your clone" gone
check "your main and the main of the server are the same" same
report
