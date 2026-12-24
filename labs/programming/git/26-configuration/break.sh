#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-lines"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main .
git config user.name Tom
git config user.email tom@example.com
printf '#!/bin/sh\necho "Backup finished"\n' > backup.sh
chmod +x backup.sh
printf 'Coffee 3.70\n' > menu.txt
git add .
git commit -q -m "Add the backup"
sed -i 's/$/\r/' backup.sh menu.txt
echo -e 'Tea 3.10\r' >> menu.txt
git add .
git commit -q -m "Sell tea"
echo "Broken. The repository is $lab"
