#!/usr/bin/env bash
# Checks the demo lab of the lesson "Recovering lost work".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/rescue-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/rescue-lab}. Run setup.sh first."; exit 1; }
winter() { [ "$(git log -1 --format=%s winter-menu)" = "Sell gingerbread" ]; }
hours() { git show main:hours.txt | grep -q '24 December'; }
loyalty() { git show main:loyalty.txt | grep -q 'One point'; }
vouchers() { git show main:vouchers.txt | grep -q 'Coffee for a week'; }
clean() { [ -z "$(git status --porcelain)" ]; }
check "the branch winter-menu is back, with both commits" winter
check "main has the opening hours for Christmas" hours
check "main has loyalty.txt from the stash" loyalty
check "main has vouchers.txt, which was never committed" vouchers
check "everything is committed" clean
report
