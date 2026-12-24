#!/usr/bin/env bash
# Use: bash check.sh ~/bash/ticket.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
run() { local out; out=$(bash "$s" "$@" 2>&1); echo "$out [$?]"; }

check "no argument" "Usage: ticket.sh AGE [DAY] [2]" "$(run)"
check "message on the error channel" "" "$(bash "$s" 2>/dev/null)"
check "not a number" "not an age: ten [2]" "$(run ten)"
check "a negative number" "not an age: -5 [2]" "$(run -5)"
check "15" "no entry [1]" "$(run 15)"
check "16" "8 [0]" "$(run 16)"
check "65" "5 [0]" "$(run 65 Friday)"
check "30 on Monday" "3 [0]" "$(run 30 Monday)"
check "70 on monday" "3 [0]" "$(run 70 monday)"
check "08 is a child" "no entry [1]" "$(run 08)"
check "12 on Monday" "no entry [1]" "$(run 12 Monday)"
finish
