#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-conflict"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'name=shop\ntimeout=30\nport=8080\n' > shop.conf
git add .
git commit -q -m "Add the settings"
git switch -q -c fast
sed -i 's/timeout=30/timeout=10/' shop.conf
git commit -q -am "Answer faster"
git switch -q main
sed -i 's/timeout=30/timeout=60/' shop.conf
printf 'retries=3\n' >> shop.conf
git commit -q -am "Wait longer for the harbour"
git merge fast > /dev/null 2>&1 || true
git add shop.conf
git commit -q -m "Merge branch 'fast'"
echo "Broken. Your repository is $lab"
