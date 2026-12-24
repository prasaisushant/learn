#!/usr/bin/env bash
# Creates ~/packs-lab: a server whose repository is much too large.
set -euo pipefail
lab="$HOME/packs-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q --bare -b main server.git
git -C server.git config uploadpack.allowFilter true
git clone -q server.git work 2> /dev/null
cd work
git switch -q -C main
git config user.name Ben
git config user.email ben@example.com
echo 'Coffee 3.70' > menu.txt
git add .
git commit -q -m "Add the menu"
for i in $(seq 1 40); do
  echo "Line $i" >> notes.txt
  git add .
  git commit -q -m "Note $i"
  case "$i" in
  12) mkdir media; head -c 9000000 /dev/urandom > media/party-video.mp4; git add .; git commit -q -m "Save the video of the party" ;;
  13) head -c 2000000 /dev/urandom > poster.png; git add .; git commit -q -m "Add the poster" ;;
  20) git rm -q -r media; git commit -q -m "Remove the video, it is too large" ;;
  esac
done
git push -q -u origin main 2> /dev/null
cd ..
rm -rf work
echo "Created $lab/server.git"
