#!/usr/bin/env bash
# Creates ~/signs-lab.
set -euo pipefail
lab="$HOME/signs-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
printf 'Coffee 3.50\n' > menu.txt
printf '#!/usr/bin/env bash\necho "delivered"\n' > deliver.sh
git add .
git commit -q -m "Add the menu"
echo 'Tea 3.10' >> menu.txt
git commit -q -am "Sell tea"
git branch old-idea
git pack-refs --all
echo 'Cocoa 3.90' >> menu.txt
git commit -q -am "Sell cocoa"
echo "Created $lab"
