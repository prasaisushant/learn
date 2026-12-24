#!/usr/bin/env bash
# Checks the demo lab of the lesson "Conflicts".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/conflict-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/conflict-lab}. Run setup.sh first."; exit 1; }
done_merge() { [ ! -e "$(git rev-parse --git-path MERGE_HEAD)" ] && git merge-base --is-ancestor autumn main; }
markers() { ! git grep -qE '^(<<<<<<<|=======|>>>>>>>)' main; }
coffee() { git show main:menu.txt | grep -qx 'Coffee 4.00' && [ "$(git show main:menu.txt | wc -l)" -eq 7 ]; }
hours() { [ "$(git show main:hours.txt)" = "Monday 8-19" ]; }
summer() { ! git cat-file -e main:summer.txt; }
message() { [ -n "$(git log -1 --merges --format=%b main)" ]; }
clean() { [ -z "$(git status --porcelain)" ]; }
check "autumn is merged into main" done_merge
check "no conflict markers are left" markers
check "coffee costs 4.00, and the rest of the menu is complete" coffee
check "open from 8 to 19" hours
check "the summer menu is gone" summer
check "the merge commit explains the decisions" message
check "nothing is left" clean
report
