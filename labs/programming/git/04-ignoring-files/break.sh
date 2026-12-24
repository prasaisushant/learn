#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-ignore"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab/data/archive"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
printf '# keep the archive index, ignore the data\ndata/\n!data/archive/index.txt\n"*.csv"\ncache.db\n' > .gitignore
echo 'rows' > cache.db
git add -f .gitignore cache.db
git commit -q -m "Ignore the data"
echo 'January: sales-01.zip' > data/archive/index.txt
echo 'station;910' > export.csv
echo 'more rows' >> cache.db
echo "Broken. Your repository is $lab"
