#!/usr/bin/env bash
# Creates ~/release-lab: a server and your clone, with version v1.0.0.
set -euo pipefail
lab="$HOME/release-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git you 2> /dev/null
cd you
git switch -q -C main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
printf 'show the menu\n' > app.txt
git add .
git commit -q -m "feat: show the menu"
git tag -a v1.0.0 -m "Version 1.0.0"
printf 'fix the empty line at the end\n' >> app.txt
git commit -q -am "fix: no empty line at the end"
printf 'switch prices off with --no-prices\n' >> app.txt
git commit -q -am "feat: add the option --no-prices"
printf '# Menu\n' > README.md
git add .
git commit -q -m "docs: explain the options"
git push -q -u origin main v1.0.0
echo "Created $lab with server.git and you. The last version is v1.0.0."
