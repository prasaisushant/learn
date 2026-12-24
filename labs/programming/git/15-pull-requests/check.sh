#!/usr/bin/env bash
# Checks the demo lab of the lesson "Pull requests and reviews".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/pr-lab}"
cd "$lab/you" 2>/dev/null || { echo "No directory $lab/you. Run setup.sh first."; exit 1; }
server() { git --git-dir="$lab/server.git" "$@"; }
has() { grep -qx "$1" <(server show main:menu.txt); }
one() { [ "$(server rev-list --count main)" -eq 2 ] && [ "$(server rev-list --merges --count main)" -eq 0 ]; }
body() { [ "$(server log -1 --format=%b main | grep -c '^\* ')" -ge 2 ]; }
only() { [ "$(server branch --format='%(refname:short)')" = main ]; }
local_only() { [ "$(git branch --format='%(refname:short)')" = main ]; }
notes() { ! git rev-parse -q --verify refs/remotes/origin/summer-drinks; }
same() { [ "$(git rev-parse main)" = "$(server rev-parse main)" ]; }
check "lemonade is on the menu, with the right format" has "Lemonade 4.50"
check "iced tea is on the menu" has "Iced tea 4.20"
check "main has got exactly one new commit (squash)" one
check "its text lists at least two commits" body
check "the server has only the branch main" only
check "your clone has only the branch main" local_only
check "the note origin/summer-drinks is gone" notes
check "your main is up to date" same
report
