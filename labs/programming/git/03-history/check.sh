#!/usr/bin/env bash
# Checks the answers of the demo lab "Reading the history". Usage: check.sh ANSWERS_FILE
source "$(dirname "$0")/../lib.sh"
file="${1:-$HOME/answers.txt}"
[ -f "$file" ] || { echo "No file $file"; exit 1; }
answer() { grep -i "^$1 *[:=]" "$file" | sed 's/^[^:=]*[:=] *//; s/ *$//'; }
is() { [ "$(answer "$1" | tr '[:upper:]' '[:lower:]')" = "$2" ]; }
check "1: number of commits of Lena" is 1 5
check "2: price of cocoa on 1 December 2025" is 2 3.60
check "3: who removed the muffins" is 3 lena
check "4: date of the first muffin" is 4 2025-11-17
check "5: old name of check.sh" is 5 check-menu.sh
check "6: number of commits that changed hours.txt" is 6 3
report
