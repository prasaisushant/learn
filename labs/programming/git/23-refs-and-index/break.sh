#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-signs"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
echo 'Coffee 3.70' > menu.txt
git add .
git commit -q -m "Add the menu"
git branch harbour
echo 'Tea 3.10' >> menu.txt
git commit -q -am "Sell tea"
printf 'ref: refs/heads/mian\n' > .git/HEAD
echo "Broken. The repository is $lab"
