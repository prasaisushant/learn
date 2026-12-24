#!/usr/bin/env bash
# Checks the demo lab of the lesson "Rewriting commits".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/tidy-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/tidy-lab}. Run setup.sh first."; exit 1; }
tea() { git show main:menu.txt | grep -qx 'Tea 3.00' && [ "$(git log -1 --format=%s main)" = "Correct the tea price" ]; }
only_tea() { ! git cat-file -e main:vouchers.txt; }
three() { [ "$(git log --format=%s main..vouchers | tr '\n' ';')" = "Explain the rules for vouchers;Limit vouchers to two years;Sell vouchers;" ]; }
content() { [ "$(git show vouchers:vouchers.txt)" = "$(printf 'Voucher 10\nVoucher 20\nValid for two years')" ]; }
typo() { ! git log -p --format= main..vouchers | grep -q yaers; }
debug() { [ -z "$(git log --format=%h vouchers -- debug.conf)" ]; }
backup() { git rev-parse --verify -q refs/heads/vouchers-backup; }
check "the tea price is on main" tea
check "main has no vouchers yet" only_tea
check "vouchers has exactly three commits with good messages" three
check "vouchers.txt has the right content" content
check "the typing mistake is in no commit" typo
check "debug.conf never existed on this branch" debug
check "there is a branch vouchers-backup" backup
report
