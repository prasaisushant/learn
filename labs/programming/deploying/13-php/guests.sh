#!/bin/bash
# Sends N slow requests at the same moment. Example: ./guests.sh 16
start=$(date +%s.%N)
for i in $(seq "$1"); do curl -s http://localhost:8140/slow & done | sort | uniq -c
printf 'finished after %.1f seconds\n' "$(echo "$(date +%s.%N) - $start" | awk '{print $1 - $3}')"
