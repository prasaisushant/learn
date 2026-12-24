#!/usr/bin/env bash
# Checks the demo lab of the lesson "Git for infrastructure". It runs your sync.sh in a copy.
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/gitops-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
[ -f sync.sh ] || { echo "WRONG  there is no $lab/sync.sh"; exit 1; }
t="$(mktemp -d)"; trap 'rm -rf "$t"' EXIT
export GIT_AUTHOR_NAME=Check GIT_AUTHOR_EMAIL=check@example.com GIT_COMMITTER_NAME=Check GIT_COMMITTER_EMAIL=check@example.com
git clone -q --bare config.git "$t/config.git"
git clone -q "$t/config.git" "$t/w"
mkdir -p "$t/state" "$t/cluster/production"
sync() { timeout 20 bash sync.sh "$t/config.git" production "$t/cluster/production" "$t/state"; }
same() { git -C "$t/config.git" show main:environments/production/menu.env | cmp -s - "$t/cluster/production/menu.env"; }
change() { sed -i "s/replicas=.*/replicas=$1/" "$t/w/environments/production/menu.env"; git -C "$t/w" commit -q -am "Change to $1"; git -C "$t/w" push -q "${@:2}" origin main; }
first() { sync && same; }
update() { change 5 && sync && same; }
drift() { echo "replicas=99" > "$t/cluster/production/menu.env"; sync && same; }
extra() { echo x > "$t/cluster/production/old.env"; sync && [ ! -e "$t/cluster/production/old.env" ]; }
forced() { git -C "$t/w" reset -q --hard HEAD~1; change 7 --force && sync && same; }
gone() { mv "$t/config.git" "$t/away"; ! sync; r=$?; mv "$t/away" "$t/config.git"; return $r; }
promoted() { git -C config.git show main:environments/production/menu.env | grep -qx version=1.4.0; }
undone() { git -C config.git log --format=%s main | grep -q '^Revert '; }
check "sync.sh brings production into the cluster" first
check "it takes over a change" update
check "it corrects a change made by hand" drift
check "it removes what is not in Git" extra
check "it survives a force push" forced
check "it reports an error if the server is not reachable" gone
check "production has version 1.4.0 at the end" promoted
check "the history shows a revert" undone
report
