#!/usr/bin/env bash
# Creates ~/hooks-lab with a server and a clone.
set -euo pipefail
lab="$HOME/hooks-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git shop 2> /dev/null
cd shop
git switch -q -C main
git config user.name "You"
git config user.email "you@example.com"
printf '#!/usr/bin/env bash\necho "Total: $(($1 + $2))"\n' > till.sh
echo "Coffee 3.70" > menu.txt
git add .
git commit -q -m "Add the till"
git push -q -u origin main
echo "Created $lab/server.git and $lab/shop"
