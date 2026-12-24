#!/usr/bin/env bash
# Checks the demo lab of the lesson "Team workflows".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/flow-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/flow-lab}. Run setup.sh first."; exit 1; }
till() { branch="$1"; shift; bash <(git show "$branch:till.sh") "$@"; }
fixed() { [ "$(till "$1" 100 100 100 | head -1)" = "Total: 300 cents" ] && [ "$(till "$1" 100 | head -1)" = "Total: 100 cents" ]; }
quiet() { [ "$(unset LOYALTY; till "$1" 100 100 | wc -l)" -eq 1 ]; }
flag() { LOYALTY=on till main 100 | grep -q 'Loyalty points'; }
picked() { git log --format=%b main..release/1.0 | grep -q 'cherry picked from commit'; }
norelease() { ! git show release/1.0:README.md && ! git show release/1.0:till.sh | grep -q Loyalty; }
gone() { ! git rev-parse -q --verify refs/heads/fix-discount; }
check "main calculates the sum correctly" fixed main
check "release/1.0 calculates the sum correctly" fixed release/1.0
check "the fix in release/1.0 says where it comes from" picked
check "release/1.0 has got nothing else from main" norelease
check "main: without the switch, no loyalty points" quiet main
check "main: with LOYALTY=on, the loyalty points appear" flag
check "the branch fix-discount has been deleted" gone
report
