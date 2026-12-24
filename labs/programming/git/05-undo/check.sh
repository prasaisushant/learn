#!/usr/bin/env bash
# Checks the demo lab of the lesson "Undoing changes".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/undo-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/undo-lab}. Run setup.sh first."; exit 1; }
order() { [ "$(cat order.txt)" = "Milk 24 l" ]; }
tea() { grep -qx 'Tea 2.90' menu.txt; }
notes() { [ -f notes.txt ] && [ "$(git status --porcelain notes.txt)" = "?? notes.txt" ]; }
message() { git log --format=%s | grep -qx 'Open until 19' && ! git log --format=%s | grep -q 'Opne'; }
reverted() { git show HEAD:menu.txt | grep -qx 'Coffee 3.50' && git log --format=%s | grep -qx 'Raise the coffee price'; }
hours() { git show HEAD:hours.txt | grep -qx 'Monday 7-19'; }
check "order.txt is back" order
check "the tea has its price again" tea
check "notes.txt is on the disk, but not staged" notes
check "the typing mistake in the message is gone" message
check "the price of the coffee was taken back with a new commit" reverted
check "the opening hours are still 7-19" hours
report
