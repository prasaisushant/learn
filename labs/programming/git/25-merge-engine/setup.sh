#!/usr/bin/env bash
# Creates ~/engine-lab with branches that will conflict.
set -euo pipefail
lab="$HOME/engine-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\nTea 3.10\n' > menu.txt
printf '# Changes\n\n- The menu exists\n' > CHANGES.md
git add .
git commit -q -m "Add the menu"
git switch -q -c summer
sed -i 's/Coffee 3.50/Coffee 3.60/' menu.txt
echo '- Summer price for coffee' >> CHANGES.md
git commit -q -am "Summer price"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
echo '- New price for coffee' >> CHANGES.md
git commit -q -am "New price"
echo "Created $lab"
