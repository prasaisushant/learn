#!/usr/bin/env bash
# Checks the demo lab of the lesson "Troubleshooting Git".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/clinic}" 2>/dev/null || { echo "No directory ${1:-$HOME/clinic}. Run setup.sh first."; exit 1; }
one() { git -C 1-lock show HEAD:menu.txt | grep -q Cocoa && [ ! -e 1-lock/.git/index.lock ]; }
two() { [ ! -d 2-middle/.git/rebase-merge ] && [ "$(git -C 2-middle log --format=%s offer | head -2 | tr '\n' '|')" = "Offer of the week|Raise the coffee price|" ] && grep -qx 'Coffee 2.00' 2-middle/menu.txt; }
three() { [ "$(git -C 3-wrong-branch rev-parse main)" = "$(git -C 3-server.git rev-parse main)" ] && [ "$(git -C 3-wrong-branch rev-list --count main..summer)" -eq 2 ]; }
four() { [ -z "$(git -C 4-all-changed status --porcelain)" ] && [ "$(git -C 4-all-changed rev-list --count HEAD)" -eq 2 ]; }
five() { git -C 5-server.git show main:menu.txt; }
check "1-lock: the cocoa is committed" one
check "2-middle: the rebase is finished, the offer is on top of the new price" two
check "3-wrong-branch: both commits are on summer, main is as on the server" three
check "4-all-changed: nothing is changed, without a new commit" four
check "5-push: main has arrived on the server" five
report
