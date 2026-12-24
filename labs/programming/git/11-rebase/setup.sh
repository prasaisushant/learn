#!/usr/bin/env bash
# Creates ~/rebase-lab: a branch that began some time ago.
set -euo pipefail
lab="$HOME/rebase-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\nCocoa 3.90\nCake 3.80\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c breakfast
printf 'Breakfast from 7 to 11\n' > breakfast.txt
git add .
git commit -q -m "Offer breakfast"
sed -i 's/Tea 2.90/Tea 2.90 (free with breakfast)/' menu.txt
git commit -q -am "Give free tea with breakfast"
printf 'Egg 1.80\n' >> breakfast.txt
git commit -q -am "Add eggs to the breakfast"
git switch -q main
sed -i 's/Tea 2.90/Tea 3.10/' menu.txt
git commit -q -am "Raise the tea price"
printf 'Monday 7-18\n' > hours.txt
git add .
git commit -q -m "Add the opening hours"
git switch -q breakfast
echo "Created $lab. You are on breakfast."
