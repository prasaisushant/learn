#!/usr/bin/env bash
# Creates ~/server-lab with an old server that has three repositories, and your clone of one of them.
set -euo pipefail
lab="$HOME/server-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Tom GIT_AUTHOR_EMAIL=tom@example.com GIT_COMMITTER_NAME=Tom GIT_COMMITTER_EMAIL=tom@example.com
mkdir old
for name in menu till website; do
  git init -q --bare -b main "old/$name.git"
  git clone -q "old/$name.git" work 2> /dev/null
  (
    cd work
    git switch -q -C main
    for i in 1 2 3; do echo "$name $i" >> "$name.txt"; git add .; git commit -q -m "Change $i in $name"; done
    git tag -a v1.0.0 -m "Version 1.0.0"
    git switch -q -c next
    git commit -q --allow-empty -m "Plan the next version"
    git push -q origin main next v1.0.0
  )
  rm -rf work
done
git clone -q old/menu.git menu
git -C menu config user.name "You"
git -C menu config user.email "you@example.com"
echo "Created $lab/old with three repositories, and your clone $lab/menu"
