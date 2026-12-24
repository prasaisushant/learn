#!/usr/bin/env bash
# Creates ten report files and one other file for the lab.
set -euo pipefail
directory=${1:?Usage: ./setup.sh DIRECTORY}
if [ -e "$directory" ]; then
    echo "$directory exists already. Delete it first, or choose another name." >&2
    exit 1
fi
mkdir -p "$directory"
for day in 01 02 03 04 05 06 07 08 09 10; do
    printf 'station;%d\nharbour;%d\n' $((10#$day * 1000)) $((10#$day * 500)) > "$directory/report-2026-12-$day.txt"
done
echo "Do not pack this file." > "$directory/notes.md"
echo "created 10 reports and notes.md in $directory"
