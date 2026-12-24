#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-merge"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c delivery
printf 'Delivery from 20 on\n' > delivery.txt
git add .
git commit -q -m "Offer delivery"
printf 'Delivery is free from 40 on\n' >> delivery.txt
git commit -q -am "Free delivery from 40 on"
git switch -q main
printf 'Monday 7-18\n' > hours.txt
git add .
git commit -q -m "Add the opening hours"
git merge -q --no-edit delivery
git revert --no-edit -m 1 HEAD > /dev/null
git switch -q delivery
printf 'Driver: Ben\n' >> delivery.txt
git commit -q -am "Name the driver"
git switch -q main
git merge -q --no-edit delivery > /dev/null 2>&1 || git merge --abort
echo "Broken. Your repository is $lab"
