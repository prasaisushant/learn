#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-menu"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab/branches/harbour"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\n' > menu.txt
git add menu.txt
git commit -q -m "Add menu"
cd branches/harbour
git init -q -b main
printf 'Fish soup 7.90\n' > harbour.txt
echo "Broken. Your repository is $lab"
