#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-files"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git till 2> /dev/null
cd till
git switch -q -C main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.70\n' > menu.txt
git add .
git commit -q -m "Add the menu"
printf 'Tea 3.10\n' >> menu.txt
git commit -q -am "Sell tea"
git push -q -u origin main
printf 'Cocoa 3.90\n' >> menu.txt
git commit -q -am "Sell cocoa"
# the power cut: three files were just being written
blob="$(git rev-parse HEAD~1:menu.txt)"
file=".git/objects/${blob:0:2}/${blob:2}"
chmod u+w "$file"
: > "$file"
: > .git/refs/heads/main
printf 'xxxx' > .git/index
echo "Broken. The repository is $lab/till, the server is $lab/server.git"
