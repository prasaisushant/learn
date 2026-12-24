#!/usr/bin/env bash
# Use: bash check.sh ~/bash/orders.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
service=$(realpath "$(dirname "$0")/service.py")
workdir
export ORDERS_URL=http://127.0.0.1:8098
python3 "$service" 8098 2>/dev/null &
pid=$!
trap 'kill "$pid" 2>/dev/null' EXIT
curl -s --retry 20 --retry-connrefused --retry-delay 1 "$ORDERS_URL/health" > /dev/null

check "get 1" "BC-1: Omar, 1240" "$(bash "$s" get 1 2>&1)"
check "get 99" $'order 99 not found\n3' "$(bash "$s" get 99 2>&1; echo $?)"
check "list, all pages" $'BC-1\tOmar\nBC-2\tHotel Sun, Harbour\nBC-3\tAnna Maria\nBC-4\tThe "Old" Mill\nBC-5\tÞórdís' "$(bash "$s" list 2>&1)"
check "sum" "15180" "$(bash "$s" sum 2>&1)"
name='Omar "Big" O\Brien & Co'
check "add" "BC-6" "$(bash "$s" add "$name" 500 2>&1)"
check "add: the name arrived unchanged" "BC-6: $name, 500" "$(bash "$s" get 6 2>&1)"
bash "$s" add Omar 'x' >/dev/null 2>&1
check "add: total is no number" "2" "$?"
bash "$s" >/dev/null 2>&1
check "no arguments" "2" "$?"
export ORDERS_URL=http://127.0.0.1:1
out=$(bash "$s" get 1 2>/dev/null); code=$?
check "nobody answers" "1 []" "$code [$out]"
finish
