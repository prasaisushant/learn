#!/usr/bin/env bash
declare -A sum
for f in $1/*.csv; do
  b=$(basename $f .csv)
  grep -v closed $f | while IFS=';' read -r day drink n; do
    sum[$b]=$(( sum[$b] + n ))
  done
  echo "$b: ${sum[$b]}" 2>/dev/null
done
exit 0
