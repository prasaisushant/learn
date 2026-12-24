#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-build"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git clone -q server.git ben 2> /dev/null
cd ben
git switch -q -C main
git config user.name Ben
git config user.email ben@example.com
cat > build.sh <<'BUILD'
#!/usr/bin/env bash
# Builds the package and writes the version into it.
version="$(git describe 2> /dev/null)" || version="unknown"
echo "Package menu-$version, changes since the last version: $(git rev-list --count "$(git describe --abbrev=0 2> /dev/null || echo HEAD)..HEAD")"
BUILD
git add .
git commit -q -m "Add the build"
git tag -a v1.4.0 -m "Version 1.4.0"
for i in 1 2 3; do echo "$i" >> menu.txt; git add .; git commit -q -m "Change $i"; done
git push -q -u origin main v1.4.0
cd ..
git clone -q --depth 1 "file://$lab/server.git" runner
echo "Broken. Ben's clone is $lab/ben, the build server has $lab/runner"
