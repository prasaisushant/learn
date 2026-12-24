#!/usr/bin/env bash
# Creates ~/recipes-tom, the repository from the old laptop in the cellar. Used by several lessons.
set -euo pipefail
lab="$HOME/recipes-tom"
[ -e "$lab" ] && { echo "$lab exists already. To start again: rm -rf $lab"; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Tom
git config user.email tom@example.com
save() { # save DATE MESSAGE
  git add -A
  GIT_AUTHOR_DATE="$1 +0000" GIT_COMMITTER_DATE="$1 +0000" git commit -q -m "$2"
}
printf 'Cheesecake\n4 eggs, 200 g sugar, 750 g curd cheese\n60 minutes at 160 degrees\n' > cheesecake.txt
save "2023-10-02 18:00:00" "Add cheesecake"
printf 'Cinnamon buns (from the grandmother of Mira)\n500 g flour, 250 ml milk, 80 g butter, 1 packet of yeast\n2 spoons of the spice mixture, see spices.txt\n25 minutes at 180 degrees\n' > buns.txt
save "2023-11-05 19:30:00" "Add the cinnamon buns of Mira's grandmother"
git switch -q -c spices
printf 'Spice mixture for the buns\n5 parts cinnamon\n2 parts cardamom\n1 part ground almonds\nand a little orange peel. This is the secret.\n' > spices.txt
save "2023-11-05 19:45:00" "Add the secret spice mixture"
git switch -q main
printf 'Apple cake\n6 apples, 250 g flour, 125 g butter\n50 minutes at 175 degrees\n' > applecake.txt
save "2023-12-10 17:15:00" "Add apple cake"
git switch -q -c do-not-open
printf 'You have opened it. Of course you have.\n\nIf you are looking for the buns: buns.txt is easy to find.\nThe spices are not. I have deleted the branch, because somebody\nbecame ill, and I was afraid that you would bake again.\n\nBut nothing in Git is gone just because its name is gone.\n\nTom\n' > letter.txt
save "2024-02-11 23:50:00" "For whoever finds this"
git switch -q main
git rm -q buns.txt
save "2024-02-12 00:05:00" "Remove bun recipe. Sorry, Mira."
git branch -q -D spices
rm -rf .git/logs
echo "Created $lab"
