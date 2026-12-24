#!/bin/bash
# Sends N requests to an address at the same moment. Example: ./ask.sh 6 /slow
start=$(date +%s.%N)
for i in $(seq "$1"); do curl -s "http://localhost:8150$2" & done | sort | uniq -c
echo "$(date +%s.%N) $start" | awk '{printf "finished after %.1f seconds\n", $1 - $2}'
