#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-server"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Ben GIT_AUTHOR_EMAIL=ben@example.com GIT_COMMITTER_NAME=Ben GIT_COMMITTER_EMAIL=ben@example.com
git init -q --bare -b main menu.git
git clone -q menu.git ben 2> /dev/null
cd ben
git switch -q -C main
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu" && git push -q -u origin main
git config user.name Ben
git config user.email ben@example.com
echo "Tea 3.10" >> menu.txt
git commit -q -am "Sell tea"
cd ../menu.git
touch refs/heads/main.lock
touch -d '3 days ago' refs/heads/main.lock
find objects -type d -exec chmod a-w {} +
echo "Broken. Ben's clone is $lab/ben, the server is $lab/menu.git"
