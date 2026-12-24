#!/usr/bin/env bash
# Checks the demo lab of the lesson "Branches".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/menu-plan}" 2>/dev/null || { echo "No directory ${1:-$HOME/menu-plan}"; exit 1; }
on_main() { [ "$(git branch --show-current)" = main ]; }
summer() { git show summer:menu.txt | grep -q '^Iced tea' && ! git show main:menu.txt | grep -q '^Iced tea'; }
main_price() { git show main:menu.txt | grep -q '^Coffee 3.70$' && git show summer:menu.txt | grep -q '^Coffee 3.50$'; }
apart() { [ "$(git rev-list --count main..summer)" -ge 1 ] && [ "$(git rev-list --count summer..main)" -ge 1 ]; }
old() { [ "$(git rev-parse first)" = "$(git rev-list --max-parents=0 main)" ]; }
gone() { ! git rev-parse --verify -q refs/heads/test && ! git rev-parse --verify -q refs/heads/tset; }
check "you are on main" on_main
check "summer has iced tea, main does not" summer
check "main has the new coffee price, summer the old one" main_price
check "both branches have a commit of their own" apart
check "the branch first points to the first commit" old
check "the branch test is gone" gone
report
