#!/usr/bin/env bash
# Checks the demo lab of the lesson "Rebase".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/rebase-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/rebase-lab}. Run setup.sh first."; exit 1; }
finished() { [ ! -d "$(git rev-parse --git-path rebase-merge)" ] && [ -z "$(git status --porcelain)" ]; }
line() { [ "$(git rev-list --merges --count main)" -eq 0 ] && [ "$(git rev-list --count main)" -eq 6 ]; }
same() { [ "$(git rev-parse main)" = "$(git rev-parse breakfast)" ]; }
tea() { git show main:menu.txt | grep -qx 'Tea 3.10 (free with breakfast)'; }
order() { [ "$(git log -3 --format=%s main | tr '\n' ';')" = "Add eggs to the breakfast;Give free tea with breakfast;Offer breakfast;" ]; }
check "no rebase is running, and nothing is left" finished
check "main is one straight line with six commits" line
check "main and breakfast point to the same commit" same
check "the tea has both changes" tea
check "the three breakfast commits are at the top, in the old order" order
report
