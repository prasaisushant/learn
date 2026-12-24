#!/usr/bin/env bash
printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt

best=$(find_best prices.txt)
echo "Most expensive: $best"

find_best() {
  echo "searching in $1"
  max=0
  cat $1 | while IFS=';' read -r name price; do
    if (( price > max )); then
      max=$price
      winner=$name
    fi
  done
  return $winner
}
