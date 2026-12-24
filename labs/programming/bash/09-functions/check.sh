#!/usr/bin/env bash
# Use: bash check.sh ~/bash/lib.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
lib() { bash -c 'source "$1"; shift; "$@"' _ "$s" "$@" 2>&1; }

check "silent when read" "" "$(lib true)"
check "to_cents 4.20, 4, 0.05" "420 400 5" "$(lib to_cents 4.20) $(lib to_cents 4) $(lib to_cents 0.05)"
check "to_cents 1.08" "108" "$(lib to_cents 1.08)"
check "from_cents 420, 5, 1200" "4.20 0.05 12.00" "$(lib from_cents 420) $(lib from_cents 5) $(lib from_cents 1200)"
check "is_number 42" "0" "$(lib is_number 42; echo $?)"
check "is_number 4x, empty" "1 1" "$(lib is_number 4x; echo $?) $(lib is_number ""; echo $?)"
check "max" "212" "$(lib max 95 212 130 8)"
check "max without arguments" "1" "$(lib max; echo $?)"
check "no variable of the caller changed" "same" "$(bash -c 'source "$1"
  before=$(set | grep -vE "^(BASH|FUNCNAME|PIPESTATUS|_=|LINENO|RANDOM|SRANDOM|SECONDS|EPOCH|before)")
  to_cents 1.00 >/dev/null; from_cents 5 >/dev/null; is_number 5; max 1 2 >/dev/null
  after=$(set | grep -vE "^(BASH|FUNCNAME|PIPESTATUS|_=|LINENO|RANDOM|SRANDOM|SECONDS|EPOCH|before|after)")
  if [[ $before == "$after" ]]; then echo same; else diff <(echo "$before") <(echo "$after"); fi' _ "$s" 2>&1)"
finish
