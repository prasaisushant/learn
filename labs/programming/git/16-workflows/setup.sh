#!/usr/bin/env bash
# Creates ~/flow-lab: version 1.0 is in production, main has moved on.
set -euo pipefail
lab="$HOME/flow-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
cat > till.sh <<'TILL'
#!/usr/bin/env bash
# till.sh CENTS CENTS ...   prints the sum
sum=0
for price in "$@"; do
  sum=$((sum + price))
done
[ "$#" -ge 3 ] && sum=$((sum - 50))
echo "Total: $sum cents"
TILL
git add .
git commit -q -m "Add the till"
git switch -q -c release/1.0
echo '1.0' > VERSION
git add .
git commit -q -m "Prepare version 1.0"
git switch -q main
echo '# The till of Blue Cup' > README.md
git add .
git commit -q -m "Explain the till"
cat >> till.sh <<'TILL'
echo "Loyalty points: TODO"
TILL
git commit -q -am "Begin with loyalty points"
echo "Created $lab. Version 1.0 in production: branch release/1.0"
