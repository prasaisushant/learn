#!/usr/bin/env bash
# Checks the demo lab of the lesson "Finding the cause".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/detective-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/detective-lab}. Run setup.sh first."; exit 1; }
[ -f answers.txt ] || { echo "Write your answers into answers.txt first."; exit 1; }
answer() { grep "^$1:" answers.txt | head -1 | cut -d: -f2- | tr -d ' '; }
subject() { [ "$(git log -1 --format=%s "$(answer "$1")")" = "$2" ]; }
who() { [ "$(answer author)" = Lena ]; }
right() { [ "$(bash <(git show HEAD:till.sh) 1070 | tail -1)" = "Tax: 70" ]; }
over() { [ ! -e .git/BISECT_LOG ]; }
check "tax: the commit that broke the tax" subject tax "Simplify the calculation"
check "author: who wrote it" who
check "sound: the commit that removed the setting sound=on" subject sound "Clean up the settings"
check "the bisect is finished" over
check "till.sh calculates the tax correctly again" right
report
