#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-submodule"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Ben GIT_AUTHOR_EMAIL=ben@example.com GIT_COMMITTER_NAME=Ben GIT_COMMITTER_EMAIL=ben@example.com
g() { git -c protocol.file.allow=always "$@"; }
for name in styles website; do git init -q --bare -b main $name.git; done
git clone -q styles.git styles-first 2> /dev/null
(cd styles-first; git switch -q -C main; echo "body { color: blue }" > cup.css; git add .; git commit -q -m "Add the colours"; git push -q -u origin main)
rm -rf styles-first
git clone -q website.git ben 2> /dev/null
cd ben
git switch -q -C main
echo "<h1>Blue Cup</h1>" > index.html
g submodule --quiet add -b main "$lab/styles.git" styles
git add . && git commit -q -m "Add the page with styles"
git push -q -u origin main
echo "h1 { color: navy }" >> styles/cup.css
git -C styles commit -q -am "Colour the headings"
git commit -q -am "Use the new colours"
git push -q --recurse-submodules=no
echo "Broken. Ben's clone is $lab/ben, the server is $lab/website.git"
