#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-branch"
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
printf 'Cake 3.80\n' >> menu.txt
git commit -q -am "Add cake"
git checkout -q HEAD~1
printf 'Waffle 4.10\n' >> menu.txt
git commit -q -am "Add waffles"
printf 'Waffle with cherries 5.20\n' >> menu.txt
git commit -q -am "Add waffles with cherries"
git checkout -q main
echo "Broken. Your repository is $lab"
