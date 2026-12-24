#!/usr/bin/env bash
# Creates ~/undo-lab with five different accidents.
set -euo pipefail
lab="$HOME/undo-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\nCake 3.80\n' > menu.txt
printf 'Monday 7-18\n' > hours.txt
git add .
git commit -q -m "Add menu and opening hours"
printf 'Milk 24 l\n' > order.txt
git add order.txt
git commit -q -m "Add the order list"
sed -i 's/Coffee 3.50/Coffee 5.30/' menu.txt
git commit -q -am "Raise the coffee price"
printf 'Monday 7-19\n' > hours.txt
git commit -q -am "Opne until 19"
rm order.txt
echo 'secret supplier price 1.10' > notes.txt
git add notes.txt
sed -i 's/Tea 2.90/Tea ???/' menu.txt
echo "Created $lab"
