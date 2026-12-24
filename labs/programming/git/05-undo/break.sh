#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-undo"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\n' > menu.txt
git add .
git commit -q -m "Add the menu"
printf 'Tea 2.90\n' >> menu.txt
git commit -q -am "Add tea"
printf 'Christmas punch 4.50\n' > winter.txt
git add .
git commit -q -m "Add the winter menu"
printf 'Hot apple juice 3.90\n' >> winter.txt
git commit -q -am "Add apple juice to the winter menu"
git reset -q --hard HEAD~2
printf 'Iced tea 3.40\n' >> menu.txt
git commit -q -am "Add iced tea"
echo "Broken. Your repository is $lab"
