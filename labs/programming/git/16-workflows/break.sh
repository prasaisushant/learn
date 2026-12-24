#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-flow"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'timeout=5\ncurrency=EUR\nlanguage=en\nprinter=yes\nretries=0\n' > shop.conf
git add .
git commit -q -m "Add the settings"
git switch -q -c release/1.0
echo '1.0' > VERSION
git add .
git commit -q -m "Prepare version 1.0"
sed -i 's/retries=0/retries=3/' shop.conf
git commit -q -am "Try again if the bank does not answer"
echo 'Call Ben before a restart' > NOTES
git add .
git commit -q -m "Note for the night shift"
echo '1.0.1' > VERSION
git commit -q -am "Prepare version 1.0.1"
git switch -q main
echo '# Shop' > README.md
git add .
git commit -q -m "Explain the shop"
sed -i 's/timeout=5/timeout=10/' shop.conf
git commit -q -am "Wait longer"
git switch -q -c release/1.1
echo '1.1' > VERSION
git add .
git commit -q -m "Prepare version 1.1"
git switch -q main
echo "Broken. Your repository is $lab"
