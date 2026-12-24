#!/usr/bin/env bash
file=${1:-count.txt}
if [ -e "$file.lock" ]; then
  exit 0
fi
touch "$file.lock"
n=$(cat "$file")
echo $((n + 1)) > "$file"
rm "$file.lock"
