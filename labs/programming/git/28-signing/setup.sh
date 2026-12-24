#!/usr/bin/env bash
# Creates ~/signing-lab with an unsigned commit.
set -euo pipefail
lab="$HOME/signing-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main shop
cd shop
git config user.name "You"
git config user.email "you@example.com"
echo "Coffee 3.70" > menu.txt
git add .
git commit -q --no-gpg-sign -m "Add the menu"
echo "Created $lab/shop"
