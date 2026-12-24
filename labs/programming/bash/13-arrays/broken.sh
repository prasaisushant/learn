#!/usr/bin/env bash
words=$@
count=()
for w in $words; do
  count[$w]=$(( count[$w] + 1 ))
done
best=""
for w in ${count[@]}; do
  if (( ${count[$w]} > ${count[$best]} )); then
    best=$w
  fi
done
echo "most frequent: $best (${count[$best]})"
