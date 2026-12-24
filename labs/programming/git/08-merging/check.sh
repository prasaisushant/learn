#!/usr/bin/env bash
# Checks the demo lab of the lesson "Merging".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/merge-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/merge-lab}. Run setup.sh first."; exit 1; }
merged() { grep -qx 'Sunday 9-14' <(git show main:hours.txt) && grep -qx 'Coffee 3.70' <(git show main:menu.txt); }
one_merge() { [ "$(git rev-list --merges --count main)" -eq 1 ]; }
linear_first() { git log --format=%s main | grep -qx 'Open on Sunday'; }
names() { [ "$(git branch --format='%(refname:short)' | sort | tr '\n' ' ')" = "idea main " ]; }
idea() { ! git merge-base --is-ancestor idea main; }
check "main has the opening hours and the new price" merged
check "there is exactly one merge commit" one_merge
check "the commits of hours are in main" linear_first
check "only the branches main and idea are left" names
check "idea is not merged" idea
report
