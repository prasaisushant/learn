#!/usr/bin/env bash
# Use: bash check.sh ~/bash/bill.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
code() { bash "$s" "$@" >/dev/null 2>&1; echo $?; }

check "3 cups" $'Cups: 3, free: 0\nTotal: 12.60' "$(bash "$s" 420 3 2>&1)"
check "25 cups, 10 percent" $'Cups: 25, free: 2\nTotal: 86.94' "$(bash "$s" 420 25 10 2>&1)"
check "leading zeros" $'Cups: 8, free: 0\nTotal: 33.60' "$(bash "$s" 0420 08 2>&1)"
check "five cents" $'Cups: 1, free: 0\nTotal: 0.05' "$(bash "$s" 5 1 2>&1)"
check "discount cut off" $'Cups: 1, free: 0\nTotal: 3.10' "$(bash "$s" 333 1 07 2>&1)"
check "no arguments" "2" "$(code)"
check "a decimal price" "2" "$(code 4.20 3)"
check "a word" "2" "$(code 420 three)"
finish
