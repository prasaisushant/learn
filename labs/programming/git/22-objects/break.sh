#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-history"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Ben
git config user.email ben@example.com
for i in $(seq 1 12); do
  echo "Day $i" >> diary.txt
  git add .
  git commit -q -m "Day $i"
done
# a home-made "release script"
echo "Version 1.0" > VERSION
git add .
tree="$(git write-tree)"
new="$(echo "Release 1.0" | git commit-tree "$tree")"
git update-ref -m "release script" refs/heads/main "$new"
echo "Broken. The repository is $lab"
