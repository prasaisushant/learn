#!/usr/bin/env bash
# Creates ~/tidy-lab: a branch with seven untidy commits.
set -euo pipefail
lab="$HOME/tidy-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c vouchers
printf 'Voucher 10\n' > vouchers.txt
git add .
git commit -q -m "Sell vouchers"
printf 'Voucher 20\n' >> vouchers.txt
git commit -q -am "more"
printf 'debug=true\n' > debug.conf
git add .
git commit -q -m "debug, remove later!!"
printf 'Valid for two yaers\n' >> vouchers.txt
git commit -q -am "Limit vouchers to two years"
printf 'Vouchers cannot be exchanged for money.\n' > rules.txt
git add .
git commit -q -m "Explain the rules for vouchers"
sed -i 's/yaers/years/' vouchers.txt
git commit -q -am "typo"
sed -i 's/Tea 2.90/Tea 3.00/' menu.txt
git commit -q -am "Correct the tea price"
echo "Created $lab. You are on vouchers."
