#!/usr/bin/env bash
# Creates ~/pr-lab: a server with a protected main, and your clone.
set -euo pipefail
source "$(dirname "$0")/server.sh"
lab="$HOME/pr-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
make_server server.git
git clone -q server.git you 2> /dev/null
cd you
git switch -q -C main
git config user.name Mira
git config user.email mira@example.com
printf 'Coffee 3.70\nTea 3.10\nCocoa 3.90\n' > menu.txt
cat > test.sh <<'TEST'
#!/usr/bin/env bash
# Each line of the menu must be: name, space, price with two decimals.
bad="$(grep -vnE '^[A-Z][A-Za-z ]* [0-9]+\.[0-9]{2}$' menu.txt)" || { echo "ok  menu.txt"; exit 0; }
echo "x   menu.txt, wrong price format in line $bad"
exit 1
TEST
git add .
git commit -q -m "Add the menu and its test"
PR_BUTTON=yes git push -q -u origin main
git config --unset user.name
git config --unset user.email
echo "Created $lab with server.git (main is protected) and you"
