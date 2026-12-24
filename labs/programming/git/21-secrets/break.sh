#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/make.sh"
lab="$HOME/broken-secret"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
command -v git-filter-repo > /dev/null || { echo "Please install it first: sudo apt install git-filter-repo"; exit 1; }
make_repo
git clone -q server.git lena
git -C lena config user.name Lena
git -C lena config user.email lena@example.com
git clone -q --no-local server.git clean
(cd clean
printf 'winter-harbour-4711==>REMOVED\n' > ../words.txt
git filter-repo --quiet --invert-paths --path config/payment.conf --replace-text ../words.txt > /dev/null 2>&1
git remote add origin "$lab/server.git"
git push -q --force origin main)
rm -rf clean words.txt you
(cd lena
printf 'Water 2.00\n' >> menu.txt
git commit -q -am "Sell water"
git pull -q --no-rebase --no-edit --allow-unrelated-histories -X ours > /dev/null 2>&1 || { git add -A; git commit -q --no-edit; }
git push -q origin main)
echo "Broken. The server is $lab/server.git, Lena's clone is $lab/lena"
