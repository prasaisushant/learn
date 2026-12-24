#!/usr/bin/env bash
# Use: bash check.sh ~/bash/visits.sh
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
head -n 12 "$here/visits.log" > small.log
check "same output, 12 lines" "$(bash "$here/slow-visits.sh" small.log)" "$(bash "$s" small.log 2>&1)"
check "all 300 lines" "$(awk '{c[$1]++; l[$1]=tolower($2)} END{for(a in c) print a, c[a], l[a], (a ~ /^10\./ ? "cafe" : "guest")}' "$here/visits.log" | LC_ALL=C sort)" "$(bash "$s" "$here/visits.log" 2>&1)"
awk 'BEGIN { for (i = 0; i < 50000; i++) print "192.0." int(i / 200) % 250 "." i % 200, "/P" i }' > big.log
out=$(timeout 5 bash "$s" big.log 2>&1)
check "50000 lines and addresses within 5 seconds" "0 50000" "$? $(wc -l <<< "$out")"
check "one of them is right" "192.0.249.199 1 /p49999 guest" "$(grep '^192.0.249.199 ' <<< "$out")"
: > empty.log
check "an empty file" "" "$(bash "$s" empty.log 2>&1)"
finish
