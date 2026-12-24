#!/usr/bin/env bash
mkdir -p sales
printf 'tea;5\ncake;7\n' > "sales/old town.csv"
printf 'tea;10\n' > sales/station.csv
for f in $(ls sales); do
  total=0
  cat $f | while IFS=; read name n; do
    total=$(( total + n ))
  done
done
echo "Total: $total"
