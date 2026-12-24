#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-prices"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\nCappuccino 4.20\nTea 2.90\n' > prices.txt
git add prices.txt
git commit -q -m "Add prices"
sed -i 's/Cappuccino 4.20/Cappuccino 0.42/' prices.txt
git add prices.txt
sed -i 's/Cappuccino 0.42/Cappuccino 4.40/' prices.txt
echo "Broken. Your repository is $lab"
