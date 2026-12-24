#!/usr/bin/env bash
# Checks the demo lab of the lesson "Working directory, index and commits".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/office}" 2>/dev/null || { echo "No directory ${1:-$HOME/office}"; exit 1; }
only() { [ "$(git show --format= --name-only "$1" | sort | tr '\n' ' ')" = "$2 " ]; }
two_commits() { [ "$(git rev-list --count HEAD)" -eq 2 ]; }
versions() { git show HEAD:hours.txt | grep -q '^Monday 7-18$' && git show :hours.txt | grep -q '^Monday 7-19$' && grep -q '^Monday 7-20$' hours.txt; }
untracked() { [ "$(git status --porcelain notes.txt)" = "?? notes.txt" ]; }
check "there are exactly two commits" two_commits
check "the first commit holds only hours.txt" only HEAD~1 hours.txt
check "the second commit changes only phones.txt" only HEAD phones.txt
check "hours.txt has three different versions" versions
check "notes.txt is untracked" untracked
report
