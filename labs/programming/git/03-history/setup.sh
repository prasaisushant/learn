#!/usr/bin/env bash
# Creates ~/menu-history, a small repository with 14 commits of three people.
set -euo pipefail
lab="${1:-$HOME/menu-history}"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
save() { # save DATE AUTHOR MESSAGE
  git add -A
  GIT_AUTHOR_DATE="$1 +0000" GIT_COMMITTER_DATE="$1 +0000" \
    git commit -q --author "$2 <${2,,}@example.com>" -m "$3"
}
printf 'Coffee 3.20\nTea 2.70\n' > menu.txt
save "2025-09-01 08:00:00" Mira "Add the menu"
printf 'Monday 7-18\nSunday closed\n' > hours.txt
save "2025-09-03 08:10:00" Mira "Add the opening hours"
printf 'Coffee 3.20\nTea 2.70\nCocoa 3.60\n' > menu.txt
save "2025-10-06 07:40:00" Lena "Add cocoa for the winter"
mkdir branches
printf 'Fish soup 7.90\n' > branches/harbour.txt
save "2025-10-20 09:00:00" You "Add the menu of the harbour branch"
sed -i 's/Coffee 3.20/Coffee 3.50/' menu.txt
save "2025-11-03 08:30:00" Mira "Raise coffee, beans became more expensive"
printf 'Muffin 2.90\n' >> menu.txt
save "2025-11-17 10:15:00" Lena "Sell muffins from the new bakery"
printf '#!/bin/bash\ngrep -q ^Coffee menu.txt || echo "no coffee on the menu"\n' > check-menu.sh
save "2025-11-24 16:00:00" You "Add a script that checks the menu"
sed -i 's/Monday 7-18/Monday 7-19/' hours.txt
save "2025-12-01 08:00:00" Mira "Open longer in December"
sed -i 's/Cocoa 3.60/Cocoa 3.90/' menu.txt
save "2025-12-22 08:05:00" Lena "Raise cocoa to 3.90"
sed -i 's/Tea 2.70/Tea 2.90/' menu.txt
save "2026-01-05 09:20:00" Mira "Raise tea, the supplier has new prices"
sed -i 's/Fish soup 7.90/Fish soup 8.40/' branches/harbour.txt
save "2026-01-12 11:45:00" Lena "Raise the fish soup"
sed -i 's/Monday 7-19/Monday 7-18/' hours.txt
save "2026-02-02 08:00:00" Mira "Close at 18 again after the winter"
sed -i '/Muffin/d' menu.txt
save "2026-02-09 07:55:00" Lena "Update menu"
git mv check-menu.sh check.sh
save "2026-02-16 15:30:00" You "Give the check script a shorter name"
echo "Created $lab with $(git rev-list --count HEAD) commits"
