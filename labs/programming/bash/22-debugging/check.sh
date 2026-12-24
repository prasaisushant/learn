#!/usr/bin/env bash
# Use: bash check.sh ~/bash/till-report.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
mkdir a b c d e
r() { bash "$s" "$1" 2>&1; }
printf '09:00 tea 100\n09:10 cake 200' > a/x.till
check "last line without a line break" $'x: 2 sales, total 300, average 150, first 09:00\nall: 300\ncake 1\ntea 1' "$(r a)"
printf '09:00 tea 100\n' > b/x.till; printf '10:00 tea 300\n10:01 tea 100\n' > b/y.till
check "each file begins at zero" $'x: 1 sales, total 100, average 100, first 09:00\ny: 2 sales, total 400, average 200, first 10:00\nall: 500\ntea 3' "$(r b)"
printf '09:00 tea 100\r\n' > c/x.till
check "Windows line end" $'x: 1 sales, total 100, average 100, first 09:00\nall: 100\ntea 1' "$(r c)"
printf '10:15 tea 100\n9:30 tea 100\n08:40 tea 100\n' > d/x.till
check "times are compared as times" $'x: 3 sales, total 300, average 100, first 08:40\nall: 300\ntea 3' "$(r d)"
printf '09:00 tea 0100\n' > "e/new shop.till"; : > e/zero.till
check "name with a space, a number with a zero in front, an empty file" $'new shop: 1 sales, total 100, average 100, first 09:00\nzero: 0 sales\nall: 100\ntea 1' "$(r e)"
check "a name of the directory with a space" "all: 100" "$(mkdir "f g"; printf '09:00 tea 100\n' > "f g/x.till"; r "f g" | grep all)"
finish
