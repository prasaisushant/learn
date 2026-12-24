#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-name"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git lena 2> /dev/null
cd lena
git switch -q -C main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git push -q -u origin main
git tag harbour
git switch -q -c harbour 2> /dev/null
printf 'Fish roll 5.90\n' >> menu.txt
git commit -q -am "Sell fish rolls"
printf 'Lemonade 4.50\n' >> menu.txt
git commit -q -am "Sell lemonade"
git switch -q main
echo "Broken. Lena's repository is $lab/lena"
