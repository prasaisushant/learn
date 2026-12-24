#!/usr/bin/env bash
# Second break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/quiet"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'open=8\nclose=18\n' > hours.conf
git add .
git commit -q -m "Add the hours"
git switch -q -c summer
printf 'open=8\nclose=20\n' > hours.conf
echo "Terrace open" > terrace.txt
git add .
git commit -q -m "Open longer in summer"
git switch -q main
printf 'open=7\nclose=18\n' > hours.conf
git commit -q -am "Open earlier"
git merge -q -s ours --no-edit summer
echo "Broken. The repository is $lab"
