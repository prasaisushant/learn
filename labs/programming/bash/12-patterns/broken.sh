#!/usr/bin/env bash
sum=0
while read -r line; do
  if [[ $line =~ "table ([0-9]*): ([0-9]*) guests" ]]; then
    sum=$(( sum + BASH_REMATCH[1] ))
  elif [[ $line =~ closed ]]; then
    echo "closed: ${BASH_REMATCH[1]}"
  fi
done
echo "guests: $sum"
