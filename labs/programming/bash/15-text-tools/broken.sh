#!/usr/bin/env bash
log=$1
limit=$2
for ip in $(cut -d' ' -f1 $log | uniq); do
  n=$(grep -c "$ip" $log)
  if [ $n > $limit ]; then
    echo "$ip $n"
  fi
done | sort -k2
