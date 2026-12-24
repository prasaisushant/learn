#!/usr/bin/env bash
# Creates three reports for the break-fix scenario. The second one has a bad line.
set -euo pipefail
directory=${1:?Usage: ./setup.sh DIRECTORY}
mkdir -p "$directory"
printf 'station;1000\nharbour;400\n' > "$directory/a.txt"
printf 'station;300\nharbour;ten\n' > "$directory/b.txt"
printf 'market;750\n' > "$directory/c.txt"
echo "created a.txt, b.txt and c.txt in $directory"
