#!/usr/bin/env bash
# till-report.sh DIR: report of all tills in DIR
# This script has six faults. Find them. The page tells you how.
shopt -s nullglob

# sum_file FILE: adds up total, count and first
sum_file() {
  while read -r time drink price; do
    [[ -n $time ]] || continue
    total=$(( total + price ))
    count=$(( count + 1 ))
    if [[ -z $first || $time < $first ]]; then first=$time; fi
    drinks[$drink]=$(( ${drinks[$drink]:-0} + 1 ))
  done < "$1"
}

declare -A drinks=()
all=0 total=0 count=0 first=""
for f in $1/*.till; do
  sum_file $f
  name=${f##*/}
  name=${name%.till}
  if (( count > 0 )); then
    echo "$name: $count sales, total $total, average $(( total / count )), first $first"
  else
    echo "$name: 0 sales"
  fi
  all=$(( all + total ))
done
echo "all: $all"
for d in "${!drinks[@]}"; do echo "$d ${drinks[$d]}"; done | sort
