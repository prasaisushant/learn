#!/usr/bin/env bash
set -euo pipefail
get() { sleep "0.$2"; [[ $1 != harbour ]] || return 1; echo "$1 $2" > /tmp/part; cat /tmp/part >> all.txt; }
rm -f all.txt
n=1
for b in centre harbour station park; do
  get "$b" "$n" &
  n=$(( n + 1 ))
done
wait
echo "ok: $(wc -l < all.txt) reports"
