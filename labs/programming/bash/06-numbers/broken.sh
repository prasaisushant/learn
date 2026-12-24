#!/usr/bin/env bash
day=$1
days=$2
left=$days-$day
percent=$(( day / days * 100 ))
echo "$left days left"
if [[ $left < 7 ]]; then
  echo "Order for the next month!"
fi
echo "$percent percent of the month are over"
