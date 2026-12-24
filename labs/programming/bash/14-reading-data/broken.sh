#!/usr/bin/env bash
count=0
cat "$1" | while read line; do
  name=$(echo $line | cut -d';' -f1)
  phone=$(echo $line | cut -d';' -f2)
  [ -z "$name" ] && break
  echo "$name: $phone"
  count=$((count + 1))
done
echo "$count people"
