#!/usr/bin/env bash
# Creates ~/conflict-lab: main and the branch autumn do not agree.
set -euo pipefail
lab="$HOME/conflict-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf '# Blue Cup\nCoffee 3.50\nTea 2.90\nCocoa 3.90\nCake 3.80\nBun 2.40\nWater 2.00\n' > menu.txt
printf 'Monday 7-18\n' > hours.txt
printf 'Iced tea 3.40\n' > summer.txt
git add .
git commit -q -m "Add menu, hours and summer menu"
git switch -q -c autumn
sed -i 's/Coffee 3.50/Coffee 3.80/' menu.txt
git commit -q -am "Raise coffee to 3.80, milk is more expensive"
printf 'Monday 8-18\n' > hours.txt
git commit -q -am "Open at 8, nobody comes at 7"
printf 'Iced tea 3.40\nLemonade 3.20\n' > summer.txt
git commit -q -am "Add lemonade to the summer menu"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise coffee to 3.70, the rent went up"
printf 'Monday 7-19\n' > hours.txt
git commit -q -am "Close at 19, people come after work"
git rm -q summer.txt
git commit -q -m "Remove the summer menu, it is October"
echo "Created $lab"
