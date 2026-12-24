#!/usr/bin/env bash
# Creates ~/merge-lab with three branches.
set -euo pipefail
lab="$HOME/merge-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\nCocoa 3.90\nCake 3.80\nBun 2.40\nWater 2.00\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c hours
echo 'Monday 7-19' > hours.txt
git add .
git commit -q -m "Add the opening hours"
echo 'Sunday 9-14' >> hours.txt
git commit -q -am "Open on Sunday"
git switch -q main
git switch -q -c prices
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git switch -q main
git switch -q -c idea
echo 'Breakfast in bed?' > idea.txt
git add .
git commit -q -m "Write down an idea"
git switch -q main
echo "Created $lab"
