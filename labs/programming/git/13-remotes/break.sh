#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-remote"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git ben 2> /dev/null
cd ben
git config user.name Ben
git config user.email ben@example.com
git switch -q -C main
echo 'Coffee 3.50' > menu.txt
git add .
git commit -q -m "Add the menu"
git push -q -u origin main 2> /dev/null
cd ..
git clone -q --single-branch server.git lena 2> /dev/null
cd ben
git switch -q -c harbour-menu
echo 'Fish roll 5.90' >> menu.txt
git commit -q -am "Sell fish rolls at the harbour"
git push -q -u origin harbour-menu 2> /dev/null
echo "Broken. Lena's clone is $lab/lena"
