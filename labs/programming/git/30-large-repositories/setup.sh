#!/usr/bin/env bash
# Creates ~/large-lab with one repository for everything (mono.git) and an empty one for films (media.git).
set -euo pipefail
lab="$HOME/large-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Asha GIT_AUTHOR_EMAIL=asha@example.com GIT_COMMITTER_NAME=Asha GIT_COMMITTER_EMAIL=asha@example.com
git init -q --bare -b main mono.git
git -C mono.git config uploadpack.allowFilter true
git init -q --bare -b main media.git
work="$(mktemp -d)"
git init -q -b main "$work"
cd "$work"
echo "One repository for everything" > README.md
for part in shop kiosk website library docs; do
  mkdir -p "$part/src" "$part/images"
  for i in $(seq 40); do echo "$part file $i" > "$part/src/file$i.txt"; done
  head -c 1500000 /dev/urandom > "$part/images/photo.jpg"
done
git add .
git commit -q -m "Put everything together"
for i in $(seq 5); do
  head -c 1500000 /dev/urandom > website/images/photo.jpg
  git commit -q -am "New photo $i"
done
git push -q "$lab/mono.git" main
rm -rf "$work"
echo "Created $lab/mono.git ($(du -sh "$lab/mono.git" | cut -f1)) and $lab/media.git"
