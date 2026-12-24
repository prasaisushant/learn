#!/usr/bin/env bash
# Use: bash check.sh ~/bash/sales-report.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
mkdir good dirty nothing

printf '2026-12-18;espresso;95\n2026-12-18;chai latte;12\n2026-12-19;espresso;08\n' > good/harbour.csv
printf '2026-12-18;espresso;130\r\n2026-12-18;chai latte;9\r\n' > "good/old town.csv"
printf '2026-12-18;crème brûlée;7' > good/station.csv
printf '2026-12-18;tea;5\n2026-12-18;tea;closed\n18.12.;tea;4\n2026-12-18;;3\n2026-12-18;tea;1;x\n' > dirty/a.csv
printf 'a\nairport\n' > dirty/branches.txt

out=$(bash "$s" good 2>/dev/null); code=$?
check "good data: exit code" "0" "$code"
check "good data: grand total" "261" "$(tail -n 1 <<< "$out" | awk '{ print $NF }')"
check "good data: row of espresso" "103 130 0 233" "$(awk '$1 == "espresso" { print $2, $3, $4, $5 }' <<< "$out")"
check "good data: name with two words" "7" "$(awk '$1 == "crème" { print $NF }' <<< "$out")"
check "csv form" $'chai latte;harbour;12\nchai latte;old town;9\nchai latte;station;0' "$(bash "$s" good csv 2>/dev/null | grep '^chai')"

out=$(bash "$s" dirty 2>err.txt); code=$?
check "bad lines: exit code" "1" "$code"
check "bad lines: they are not counted" "5" "$(tail -n 1 <<< "$out" | awk '{ print $NF }')"
check "bad lines: file and number" "2 3 4 5" "$(grep -oE 'a\.csv:[0-9]+:' err.txt | grep -oE '[0-9]+' | sort -n | paste -sd' ')"
check "missing branch is named" "yes" "$(grep -q airport err.txt && echo yes || echo no)"
bash "$s" nothing >/dev/null 2>&1; a=$?
bash "$s" none >/dev/null 2>&1; b=$?
bash "$s" >/dev/null 2>&1; c=$?
check "no report: exit codes" "2 2 2" "$a $b $c"
finish
