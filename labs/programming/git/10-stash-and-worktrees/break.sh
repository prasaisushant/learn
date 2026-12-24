#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-stash"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\nTea 2.90\nCocoa 3.90\n' > menu.txt
git add .
git commit -q -m "Add the menu"
sed -i 's/Tea 2.90/Tea 3.10/' menu.txt
printf 'Plum cake 4.20\n' >> menu.txt
git stash push -q
sed -i 's/Tea 2.90/Tea 3.00/' menu.txt
git commit -q -am "Raise the tea price"
git stash pop > /dev/null 2>&1 || true
echo "Broken. Your repository is $lab"
