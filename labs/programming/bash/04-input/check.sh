#!/usr/bin/env bash
# Use: bash check.sh ~/bash/order.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
usage="Usage: order.sh BRANCH THING..."

check "--help, output and code" "$usage 0" "$(bash "$s" --help 2>/dev/null) $(bash "$s" --help >/dev/null 2>&1; echo $?)"
check "-h, output and code" "$usage 0" "$(bash "$s" -h 2>/dev/null) $(bash "$s" -h >/dev/null 2>&1; echo $?)"
check "no argument: message on the error channel" "$usage" "$(bash "$s" 2>&1 >/dev/null)"
check "one argument: exit code" "2" "$(bash "$s" harbour >/dev/null 2>&1; echo $?)"
check "one thing" $'Order for harbour\n- milk\n1 things' "$(bash "$s" harbour milk 2>&1)"
check "names with spaces" $'Order for old town\n- oat milk\n- sugar\n2 things' "$(bash "$s" "old town" "oat milk" sugar 2>&1)"
check "a star stays a star" $'Order for *\n- *\n1 things' "$(bash "$s" "*" "*" 2>&1)"
finish
