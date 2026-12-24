#!/usr/bin/env bash
# Creates ~/remote-lab with a small "server" (a bare repository) and Lena's clone.
set -euo pipefail
lab="$HOME/remote-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git lena 2> /dev/null
cd lena
git config user.name Lena
git config user.email lena@example.com
git switch -q -C main
printf 'Coffee 3.50\nTea 2.90\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git push -q -u origin main 2> /dev/null
git switch -q -c old-idea
echo 'Breakfast on the roof?' > idea.txt
git add .
git commit -q -m "Write down an idea"
git push -q -u origin old-idea 2> /dev/null
git switch -q main
echo "Created $lab with server.git and lena"
