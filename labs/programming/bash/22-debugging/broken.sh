#!/usr/bin/env bash
max=0
bigger() {
  max=$1
  [[ $2 > $max ]] && max=$2
  echo $max
}
for n in "$@"; do
  max=$(bigger $max $n)
done
echo "largest: $max"
