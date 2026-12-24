#!/usr/bin/env bash
# Break-fix scenario: adds two commits to ~/menu-history. Do not read this file before you have solved it.
set -euo pipefail
cd "$HOME/menu-history"
save() {
  git add -A
  GIT_AUTHOR_DATE="$1 +0000" GIT_COMMITTER_DATE="$1 +0000" \
    git commit -q --author "$2 <${2,,}@example.com>" -m "$3"
}
sed -i 's/Sunday closed/Sunday 9-14/' hours.txt
sed -i 's/Coffee 3.50/Coffee 3.05/' menu.txt
save "2026-02-20 17:58:00" Lena "Open on Sunday"
printf 'Lemonade 3.20\n' >> menu.txt
save "2026-02-23 08:10:00" Mira "Add lemonade"
echo "Two more commits are in ~/menu-history"
