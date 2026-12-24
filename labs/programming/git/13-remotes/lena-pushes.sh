#!/usr/bin/env bash
# Plays Lena: she commits the opening hours on main and pushes them.
set -euo pipefail
cd "$HOME/remote-lab/lena"
[ -e hours.txt ] && { echo "Lena has already pushed."; exit 1; }
echo 'Monday 7-19' > hours.txt
git add .
git commit -q -m "Add the opening hours"
git push -q origin main
echo "Lena has pushed the opening hours to main."
