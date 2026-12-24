#!/usr/bin/env bash
# Use: bash check.sh ~/bash/till.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir

printf '09:12;tea;320\n\n# lunch\n12:01;flat white;0420\n' > a.csv
printf '14:00;cake;450\r\n15:30;mint tea;100' > "b b.csv"
printf 'x;tea;1\n09:00;;5\n09:00;tea;4,5\n09:00;tea;5;6\n10:00;tea;7' > bad.csv
: > empty.csv

check "one file" $'2 sales, total 740\nlast: flat white' "$(bash "$s" a.csv 2>&1)"
check "last line without a line break" $'2 sales, total 550\nlast: mint tea' "$(bash "$s" "b b.csv" 2>&1)"
check "two files" $'4 sales, total 1290\nlast: mint tea' "$(bash "$s" a.csv "b b.csv" 2>&1)"
check "bad lines: messages" $'bad.csv:1: bad line\nbad.csv:2: bad line\nbad.csv:3: bad line\nbad.csv:4: bad line' "$(bash "$s" a.csv bad.csv 2>&1 >/dev/null)"
check "bad lines: result and code" $'1 sales, total 7\nlast: tea\n1' "$(bash "$s" bad.csv 2>/dev/null; echo $?)"
check "empty file" $'0 sales, total 0\n0' "$(bash "$s" empty.csv 2>&1; echo $?)"
check "no such file" $'cannot read none.csv\n2' "$(bash "$s" none.csv 2>&1; echo $?)"
check "an empty fourth column is too many" $'fourth.csv:1: bad line' "$(printf '09:00;tea;5;\n' > fourth.csv; bash "$s" fourth.csv 2>&1 >/dev/null)"
bash "$s" >/dev/null 2>&1
check "no arguments" "2" "$?"
finish
