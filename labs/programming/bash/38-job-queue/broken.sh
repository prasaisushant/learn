#!/usr/bin/env bash
# prints all orders in orders.txt
while read -r order; do
  n=$((n + 1))
  echo "$order" > slip-$n.txt
  sed -i 1d orders.txt
done < orders.txt
