#!/usr/bin/env bash
# Checks the demo lab of the lesson "References and the index".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/signs-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/signs-lab}. Run setup.sh first."; exit 1; }
night() { [ "$(git log -1 --format=%s refs/heads/night)" = "Add the menu" ]; }
star() { [ "$(git symbolic-ref refs/heads/current)" = refs/heads/main ]; }
gone() { ! git rev-parse -q --verify refs/heads/old-idea && ! grep -q old-idea .git/packed-refs; }
mode() { git ls-tree main deliver.sh | grep -q ^100755; }
price() { [ "$(git show main:menu.txt | head -1)" = "Coffee 3.70" ]; }
file() { [ "$(head -1 menu.txt)" = "Coffee 3.50" ]; }
check "the branch night stands on the first commit" night
check "current is a symbolic reference to main" star
check "old-idea is deleted, also in packed-refs" gone
check "deliver.sh is executable in the commit" mode
check "the commit has the coffee for 3.70 ..." price
check "... but the file in your folder still says 3.50" file
report
