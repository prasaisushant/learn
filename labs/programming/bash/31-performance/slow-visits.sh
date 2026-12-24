#!/usr/bin/env bash
# Correct, but terribly slow. Prints: ADDRESS VISITS LAST-PAGE KIND
file=$1
for address in $(cat "$file" | cut -d' ' -f1 | LC_ALL=C sort | uniq); do
  count=0
  last=
  while read -r line; do
    a=$(echo "$line" | cut -d' ' -f1)
    if [ "$a" = "$address" ]; then
      count=$(expr $count + 1)
      last=$(echo "$line" | cut -d' ' -f2 | tr 'A-Z' 'a-z')
    fi
  done < "$file"
  if echo "$address" | grep -q '^10\.'; then
    kind=cafe
  else
    kind=guest
  fi
  echo "$address $count $last $kind"
done
