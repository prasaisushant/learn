#!/usr/bin/env bash
# Use: bash check.sh ~/bash/order.sh
# The "attacks" only try to create an empty file in a temporary directory.
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
mkdir orders evil
printf 'Tea;280\nEspresso;250\nFlat White;420\n' > menu.csv
run() { bash "$s" "$@" 2> err; }

out=$(run 7 2 Tea; run 07 08 "Flat White"; run 12 1 Espresso)
check "good orders" $'ok\nok\nok' "$out"
check "the written lines" $'2;Tea;560\n8;Flat White;3360\n1;Espresso;250' "$(cat orders/7.txt orders/12.txt 2>&1)"
check "rights of the files" "600" "$(stat -c %a orders/7.txt 2>&1)"

before=$(cat orders/*; ls orders)
bad=0
try() {
  local code=0
  run "$@" > /dev/null || code=$?
  if [[ $code != 2 || $(wc -l < err) != 1 ]]; then
    bad=$((bad + 1)); printf 'not refused rightly (code %s, %s error lines):' "$code" "$(wc -l < err)"; printf ' %q' "$@"; echo
  fi
}
evil='a[$(touch HACKED)]'
try "$evil" 1 Tea;  try 1 "$evil" Tea;  try 1 1 "$evil"
try '$(touch HACKED)' 1 Tea; try 1 1 'Tea; touch HACKED'; try 1 1 '`touch HACKED`'
try ../x 1 Tea; try 1/../2 1 Tea; try 0 1 Tea; try 100 1 Tea; try -1 1 Tea; try "" 1 Tea
try 1 0 Tea; try 1 21 Tea; try 1 1.5 Tea; try 1 "" Tea
try 1 1 '.*'; try 1 1 '*'; try 1 1 'Te'; try 1 1 ''; try 1 1 $'Tea\n9;Tea;0'; try 1 1
check "22 bad inputs refused" "0" "$bad"
check "nothing was written" "$before" "$(cat orders/*; ls orders)"
for c in awk gawk grep sed cat cut tr head date bc; do printf '#!/bin/sh\ntouch "%s/HACKED"\n' "$PWD" > "evil/$c"; done
chmod +x evil/*
check "foreign programs in the PATH" "ok" "$(PATH="$PWD/evil:$PATH" bash "$s" 3 1 Tea 2>&1)"
check "no attack was successful" "no" "$([[ -e HACKED ]] && echo yes || echo no)"
finish
