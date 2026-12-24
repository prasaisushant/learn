#!/usr/bin/env bash
# Creates ~/rescue-lab, in which four things have been lost.
set -euo pipefail
lab="$HOME/rescue-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.70\nTea 3.10\n' > menu.txt
git add .
git commit -q -m "Add the menu"
# 1. a deleted branch
git switch -q -c winter-menu
printf 'Hot punch 4.80\n' >> menu.txt
git commit -q -am "Sell hot punch"
printf 'Gingerbread 2.20\n' >> menu.txt
git commit -q -am "Sell gingerbread"
git switch -q main
git branch -q -D winter-menu
# 2. a commit thrown away with reset
printf '24 December 8-13\n' > hours.txt
git add .
git commit -q -m "Add the opening hours for Christmas"
git reset -q --hard HEAD~1
# 3. a dropped stash
printf 'One point for each euro\n' > loyalty.txt
git add loyalty.txt
git stash push -q -m "Loyalty points, half finished"
git stash drop -q
# 4. a file that was only added
printf 'Voucher texts\n10 euros: "A little break"\n20 euros: "Coffee for a week"\n' > vouchers.txt
git add vouchers.txt
git reset -q --hard
echo "Created $lab. Four things are missing."
