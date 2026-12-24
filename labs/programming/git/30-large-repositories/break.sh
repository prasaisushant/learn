#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-lfs"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Asha GIT_AUTHOR_EMAIL=asha@example.com GIT_COMMITTER_NAME=Asha GIT_COMMITTER_EMAIL=asha@example.com
export GIT_CONFIG_GLOBAL="$lab/.config" GIT_LFS_SKIP_SMUDGE=0
printf '[init]\n\tdefaultBranch = main\n' > "$GIT_CONFIG_GLOBAL"
git init -q --bare media.git
git clone -q media.git asha 2> /dev/null
cd asha
git switch -q -C main
git lfs install --local > /dev/null
git lfs track '*.mp4' > /dev/null
head -c 3000000 /dev/urandom > film.mp4
git add . && git commit -q -m "Add the film"
git push -q origin main > /dev/null 2>&1
cd ..
export GIT_AUTHOR_NAME=Ben GIT_COMMITTER_NAME=Ben GIT_AUTHOR_EMAIL=ben@example.com GIT_COMMITTER_EMAIL=ben@example.com
git clone -q media.git ben
cd ben
head -c 2000000 /dev/urandom > trailer.mp4
git add trailer.mp4 && git commit -q -m "Add the trailer"
git push -q origin main
cd ..
git clone -q media.git website
rm "$GIT_CONFIG_GLOBAL"
echo "Broken. The website is $lab/website, the server is $lab/media.git"
