#!/usr/bin/env bash
# Checks the demo lab of the lesson "SSH keys, tokens and access".
source "$(dirname "$0")/../lib.sh"
lab="$HOME/ssh-lab"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
cfg() { ssh -G "$1" 2>/dev/null | grep -qix "$2 $3"; }
exists() { [ "$(stat -c %a "$HOME/.ssh/$1")" = 600 ] && [ -f "$HOME/.ssh/$1.pub" ]; }
host() { cfg lab-git hostname 127.0.0.1 && cfg lab-git port 2222 && cfg lab-git identitiesonly yes; }
arrived() { [ "$(git --git-dir=server/repos/menu.git rev-list --count main)" -ge 2 ]; }
reads() { git ls-remote lab-deploy:menu.git; }
nowrite() { reads && ! git -C "$lab/deploy" push origin HEAD:refs/heads/test-of-the-check; }
two() { [ "$(grep -o 'ssh-ed25519 [^ ]*' server/authorized_keys | sort -u | wc -l)" -ge 2 ]; }
check "there is a key lab_you, and only you can read it" exists lab_you
check "there is a key lab_deploy, and only you can read it" exists lab_deploy
check "lab-git is in your SSH settings" host
check "the server knows two different keys" two
check "your commit has arrived on the server" arrived
check "the deploy key can read" reads
check "the deploy key cannot write" nowrite
report
