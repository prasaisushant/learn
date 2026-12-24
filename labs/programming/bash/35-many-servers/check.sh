#!/usr/bin/env bash
# Use: bash check.sh ~/bash/fleet.sh
# Starts four practice servers on 127.0.0.1, ports 2301 to 2304, and stops them at the end.
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export SERVERS=$PWD/servers FIRST_PORT=2301
bash "$here/servers.sh" start > /dev/null || exit 1
trap 'bash "$here/servers.sh" stop > /dev/null' EXIT
sleep 0.5
mkdir path
printf '#!/bin/sh\nexec %s -F "%s/ssh_config" "$@"\n' "$(command -v ssh)" "$SERVERS" > path/ssh
chmod +x path/ssh
PATH=$PWD/path:$PATH

printf '# the shops\nweb1\n\nweb2   # new\nweb3' > hosts
check "a command on each, in the order of the list" $'web1: web1\nweb2: web2\nweb3: web3|0' "$(bash "$s" hosts hostname 2>/dev/null)|$?"
check "arguments arrive whole" $'web1: [a  b] [$HOME] [x;y]\nweb2: [a  b] [$HOME] [x;y]\nweb3: [a  b] [$HOME] [x;y]' "$(bash "$s" hosts printf '[%s] [%s] [%s]\n' 'a  b' '$HOME' 'x;y' 2>/dev/null)"
check "each line gets the name" "9" "$(bash "$s" hosts seq 3 2>/dev/null | grep -cE '^web[123]: [123]$')"
rm "$SERVERS/web2/app/version"
out=$(bash "$s" hosts cat app/version 2> err); code=$?
check "one failed: the others count, code 1" $'web1: 1.2.0\nweb3: 1.2.0|1' "$out|$code"
check "summary" "fleet: 2 ok, 1 failed (web2), 0 unreachable" "$(grep '^fleet:' err)"
printf 'web1\nbroken1\n' > two
bash "$s" two true > /dev/null 2> err; code=$?
check "unreachable is not failed" "fleet: 1 ok, 0 failed, 1 unreachable (broken1)|1" "$(grep '^fleet:' err)|$code"
from=$EPOCHREALTIME
bash "$s" hosts sleep 1 > /dev/null 2>&1
check "side by side" "yes" "$(awk -v a="$from" -v b="$EPOCHREALTIME" 'BEGIN { print (b - a < 2.5) ? "yes" : "no" }')"
bash "$s" hosts > /dev/null 2>&1; a=$?
bash "$s" /none true > /dev/null 2>&1; b=$?
check "wrong usage" "2 2" "$a $b"
finish
