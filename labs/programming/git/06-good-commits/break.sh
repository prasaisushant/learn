#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-hour"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf 'timeout=30\nretries=3\nport=8080\nname=blue-cup\nlog=info\npath=/var/www\ncolour=blue\nlanguage=en\n' > shop.conf
git add .
git commit -q -m "Add the settings of the web shop"
sed -i -e 's/timeout=30/timeout=3/' -e 's/language=en/language=en,ne/' shop.conf
printf 'Namaste\n' > hello-ne.txt
git add .
git commit -q -m "Stuff"
echo "Broken. Your repository is $lab"
