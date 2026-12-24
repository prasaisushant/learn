#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-rename"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
{ echo '# Prices'; for i in Coffee Tea Cocoa Water Lemonade Juice Cake Bun Bread Soup; do echo "$i 3.00"; done; } > prices.txt
git add .
git commit -q -m "Add the prices"
git switch -q -c lena
sed -i 's/^Soup 3.00/Soup 6.50/' prices.txt
git commit -q -am "The soup costs 6.50"
git switch -q main
git config user.name Ben
git mv prices.txt menu.txt
sed -i -E '2,7s/^(.*) 3.00$/\1 3.00 EUR/' menu.txt
git commit -q -am "Nicer menu, new name"
git config user.name Lena
echo "Broken. The repository is $lab, Lena's branch is lena"
