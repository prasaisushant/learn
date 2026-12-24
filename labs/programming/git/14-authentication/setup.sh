#!/usr/bin/env bash
# Starts a small Git server over SSH in ~/ssh-lab, only on this computer.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
lab="$HOME/ssh-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
[ -x /usr/sbin/sshd ] || { echo "Please install the SSH server first: sudo apt install openssh-server"; exit 1; }
mkdir -p "$lab/server/repos"
cd "$lab"
git init -q --bare -b main server/repos/menu.git
git init -q -b main tmp
cd tmp
git config user.name Mira
git config user.email mira@example.com
echo 'Coffee 3.50' > menu.txt
git add .
git commit -q -m "Add the menu"
git push -q ../server/repos/menu.git main
cd ..
rm -rf tmp
bash "$here/server.sh" start "$lab/server" 2222
echo "Repository: menu.git"
