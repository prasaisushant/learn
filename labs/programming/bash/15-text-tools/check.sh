#!/usr/bin/env bash
# Use: bash check.sh ~/bash/logstat.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir

cat > shop.log <<'END'
10.0.5.9 /menu 200 120
10.0.5.17 /order 201 340
10.0.5.9 /menu 200 95
10.0.7.3 /menu 500 2100
10.0.5.9 /img/cup.png 200 20
10.0.7.3 /order 500 1800
10.0.5.17 /about 200 110
10.0.5.9 /menu 503 1000
END
printf '10.0.7.3\n10.0.5.17\n10.0.5.99\n' > known.txt

check "pages" $'4 /menu\n2 /order\n1 /about\n1 /img/cup.png' "$(bash "$s" pages shop.log 2>&1)"
check "slow" $'10.0.7.3 /menu 500 2100\n10.0.7.3 /order 500 1800' "$(bash "$s" slow shop.log 1000 2>&1)"
bash "$s" slow shop.log 5000 >/dev/null 2>&1
check "slow: nothing found" "1" "$?"
check "errors" $'10.0.5.9 1\n10.0.7.3 2' "$(bash "$s" errors shop.log 2>&1)"
check "new" "10.0.5.9" "$(bash "$s" new shop.log known.txt 2>&1)"
bash "$s" dance shop.log >/dev/null 2>&1
check "unknown command" "2" "$?"
bash "$s" pages none.log >/dev/null 2>&1
check "missing file" "2" "$?"
bash "$s" slow shop.log 'system("touch hacked")' >/dev/null 2>&1
check "a limit that is no number" "2 no" "$? $([[ -e hacked ]] && echo yes || echo no)"
check "without 'while read'" "0" "$(grep -cE 'while .*read' "$s")"
finish
