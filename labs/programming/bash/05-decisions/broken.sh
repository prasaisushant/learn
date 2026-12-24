#!/usr/bin/env bash
cups=$1
day=$2
if [ $cups > 100 ]; then
  echo "enough"
elif [[ $day="Sunday" ]]; then
  echo "closed today"
else
  echo "order" && cp order.txt /srv/supplier/ 2>/dev/null || echo "order failed"
fi
