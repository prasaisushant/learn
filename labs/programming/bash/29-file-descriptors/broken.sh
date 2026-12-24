#!/usr/bin/env bash
exec 2>&1 > work.log
total() {
  for f in "$@"; do
    echo "reading $f"
    n=$(wc -l < "$f")
    sum=$((sum + n))
  done
  echo $sum
}
result=$(total "$@")
echo "Total: $result"
