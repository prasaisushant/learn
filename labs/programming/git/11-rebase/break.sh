#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-rebase"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c card
printf 'Cards accepted\n' > card.txt
git add .
git commit -q -m "Accept cards"
sed -i 's/Coffee 3.50/Coffee 3.50 (card: from 2 cups)/' menu.txt
git commit -q -am "Accept cards from two cups on"
printf 'No fee\n' >> card.txt
git commit -q -am "Take no fee for cards"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git switch -q card
git rebase main > /dev/null 2>&1 || true
GIT_EDITOR=true git rebase --skip > /dev/null 2>&1
echo "Broken. Your repository is $lab"
