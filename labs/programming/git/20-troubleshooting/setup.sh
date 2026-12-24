#!/usr/bin/env bash
# Creates ~/clinic with five small repositories. Each one has a problem.
set -euo pipefail
lab="$HOME/clinic"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
new() { # new NAME: a repository with one commit
  git init -q -b main "$1"
  git -C "$1" config user.name "You"
  git -C "$1" config user.email "you@example.com"
  printf 'Coffee 3.70\nTea 3.10\n' > "$1/menu.txt"
  git -C "$1" add .
  git -C "$1" commit -q -m "Add the menu"
}
# 1: an old lock
new 1-lock
echo 'Cocoa 3.90' >> 1-lock/menu.txt
touch 1-lock/.git/index.lock
# 2: a rebase that somebody left in the middle
new 2-middle
(cd 2-middle
git switch -q -c offer
sed -i 's/Coffee 3.70/Coffee 2.00/' menu.txt
git commit -q -am "Offer of the week"
git switch -q main
sed -i 's/Coffee 3.70/Coffee 3.90/' menu.txt
git commit -q -am "Raise the coffee price"
git switch -q offer
git rebase main > /dev/null 2>&1 || true)
# 3: commits on the wrong branch
new 3-wrong-branch
(cd 3-wrong-branch
git init -q --bare -b main ../3-server.git
git remote add origin ../3-server.git
git push -q -u origin main
echo 'Lemonade 4.50' >> menu.txt
git commit -q -am "Sell lemonade"
echo 'Iced tea 4.20' >> menu.txt
git commit -q -am "Sell iced tea")
# 4: everything looks changed
new 4-all-changed
(cd 4-all-changed
for i in a b c d; do echo "$i" > "$i.txt"; done
git add .
git commit -q -m "Add four files"
chmod 755 ./*.txt)
# 5: the push goes nowhere
new 5-push
(cd 5-push
git init -q --bare -b main ../5-server.git
git remote add origin ../5-servr.git)
echo "Created $lab with five patients."
