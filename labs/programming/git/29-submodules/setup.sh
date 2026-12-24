#!/usr/bin/env bash
# Creates ~/submodule-lab with two "servers": styles.git and website.git.
set -euo pipefail
lab="$HOME/submodule-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Asha GIT_AUTHOR_EMAIL=asha@example.com GIT_COMMITTER_NAME=Asha GIT_COMMITTER_EMAIL=asha@example.com
for name in styles website; do git init -q --bare -b main $name.git; done
work="$(mktemp -d)"
git clone -q styles.git "$work/styles" 2> /dev/null
cd "$work/styles"
git switch -q -C main
echo "body { color: blue }" > cup.css
git add . && git commit -q -m "Add the colours" && git tag -a v1.0.0 -m "Version 1.0.0"
echo "h1 { color: navy }" >> cup.css
git commit -q -am "Colour the headings" && git tag -a v1.1.0 -m "Version 1.1.0"
echo "/* unfinished */" >> cup.css
git commit -q -am "Start the new design"
git push -q origin main v1.0.0 v1.1.0
cd "$lab"
git clone -q website.git "$work/website" 2> /dev/null
cd "$work/website"
git switch -q -C main
echo '<link rel="stylesheet" href="styles/cup.css"><h1>Blue Cup</h1>' > index.html
git add . && git commit -q -m "Add the page" && git push -q origin main
rm -rf "$work"
echo "Created $lab/styles.git and $lab/website.git"
