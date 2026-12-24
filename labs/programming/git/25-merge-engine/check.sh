#!/usr/bin/env bash
# Checks the demo lab of the lesson "Diff and merge inside".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/engine-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/engine-lab}. Run setup.sh first."; exit 1; }
on() { [ "$(git config rerere.enabled)" = true ]; }
known() { [ -n "$(find .git/rr-cache -name postimage)" ]; }
union() { [ "$(git check-attr merge CHANGES.md)" = "CHANGES.md: merge: union" ]; }
both() { git show main:CHANGES.md | grep -q Summer && git show main:CHANGES.md | grep -q 'New price' && ! git show main:CHANGES.md | grep -q '<<<'; }
price() { grep -qx 'Coffee 3.65' menu.txt && ! grep -q '<<<' menu.txt; }
merged() { git merge-base --is-ancestor summer main; }
replay() { base="$(git merge-base replay main)"; [ "$(git log -1 --format=%s replay)" = "Summer price" ] && [ "$base" = "$(git rev-parse main^1)" ] && git show replay:menu.txt | grep -qx "Coffee 3.65"; }
check "rerere is turned on" on
check "rerere knows a solution" known
check "CHANGES.md has the merge driver union" union
check "both changes are in CHANGES.md" both
check "the coffee costs 3.65" price
check "summer is merged into main" merged
check "replay stands on the new main, with the remembered solution" replay
report
