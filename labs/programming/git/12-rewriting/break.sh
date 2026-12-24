#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-rewrite"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'Coffee 3.50\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c party
for n in "Balloons" "Music from 18 on" "Cake for 40 people" "Invite the neighbours"; do
  echo "$n" >> party.txt
  git add .
  git commit -q -m "Plan: $n"
done
GIT_SEQUENCE_EDITOR='sed -i /Music/d' git rebase -i main > /dev/null 2>&1 || true
printf 'Balloons\nCake for 40 people\n' > party.txt
git add party.txt
GIT_EDITOR=true git rebase --continue > /dev/null 2>&1 || true
printf 'Balloons\nCake for 40 people\nInvite the neighbours\n' > party.txt
git add party.txt
GIT_EDITOR=true git rebase --continue > /dev/null 2>&1 || true
echo "Broken. Your repository is $lab"
