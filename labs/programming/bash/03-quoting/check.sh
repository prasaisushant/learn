#!/usr/bin/env bash
# Use: bash check.sh ~/bash/label.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir

check "simple name, message" "Saved: out/espresso.txt" "$(bash "$s" espresso 2.50 out 2>&1)"
check "simple name, content" '"espresso" costs $2.50' "$(cat out/espresso.txt 2>&1)"
check "spaces, message" "Saved: old town/chai latte.txt" "$(bash "$s" "chai latte" 4.20 "old town" 2>&1)"
check "spaces, content" '"chai latte" costs $4.20' "$(cat "old town/chai latte.txt" 2>&1)"
bash "$s" "*" "3  50" stars >/dev/null 2>&1
check "star and two spaces" '"*" costs $3  50' "$(cat "stars/*.txt" 2>&1)"
check "nothing else was created" $'old town\nout\nstars' "$(ls -1)"
finish
