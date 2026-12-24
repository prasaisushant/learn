#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-release"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git ben 2> /dev/null
cd ben
git switch -q -C main
git config user.name Ben
git config user.email ben@example.com
printf 'Coffee 3.70\nTea 3.10\n' > menu.txt
git add .
git commit -q -m "Raise the prices"
git tag -a v1.2.0 -m "Version 1.2.0"
git push -q -u origin main v1.2.0
cd ..
git clone -q server.git station
cd ben
printf 'Coffee 3.70\nTea 3.10\nCocoa 3.90\n' > menu.txt
git commit -q -am "Forgot the cocoa"
git tag -f -a v1.2.0 -m "Version 1.2.0" > /dev/null
git push -q -f origin main v1.2.0
cd ..
git clone -q server.git harbour
for i in station harbour; do git -C "$i" switch -q --detach v1.2.0; done
echo "Broken. Look at $lab/station and $lab/harbour"
