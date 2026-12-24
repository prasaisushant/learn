#!/usr/bin/env bash
# Creates ~/stash-lab: Lena is in the middle of something.
set -euo pipefail
lab="$HOME/stash-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
printf 'Airport 5-22\nStation 6-20\n' > hours.txt
git add .
git commit -q -m "Add menu and hours"
git branch release
git switch -q -c autumn
printf 'Pumpkin soup 6.20\n' >> menu.txt
git commit -q -am "Start the autumn menu"
printf 'Apple tea 3.30\n' >> menu.txt
printf 'ask the baker about plum cake\n' > ideas.txt
echo "Created $lab. You are on autumn, with unfinished work."
