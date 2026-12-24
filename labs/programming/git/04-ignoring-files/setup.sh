#!/usr/bin/env bash
# Creates ~/reports, a repository in which somebody has committed too much.
set -euo pipefail
lab="$HOME/reports"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab/build" "$lab/branches"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
echo 'echo "sales today"' > sumary.sh
echo 'MAIL_PASSWORD=not-a-real-one' > settings.env
echo 'started' > today.log
git add sumary.sh settings.env today.log
git commit -q -m "Add everything"
echo '<h1>Sales</h1>' > build/report.html
echo 'started' > branches/harbour.log
echo 'the evening when the till was wrong' > important.log
echo "Created $lab"
