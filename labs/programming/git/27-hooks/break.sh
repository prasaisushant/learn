#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-hooks"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main .
git config user.name Ben
git config user.email ben@example.com
mkdir .githooks
cat > .githooks/pre-commit <<'HOOK'
#!/usr/bin/env bash
# No price may be 0.
if grep -qE ' 0(\.0+)?$' menu.txt; then
  echo "pre-commit: a price is 0"
fi
HOOK
echo "Coffee 3.70" > menu.txt
git add .
git commit -q -m "Add the menu and a hook"
git config core.hooksPath .githook
echo "Tea 0.00" >> menu.txt
git commit -q -am "Sell tea"
echo "Broken. The repository is $lab"
