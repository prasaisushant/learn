#!/usr/bin/env bash
# Checks the demo lab of the lesson "Running a Git server".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/server-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
refs() { git -C "$1" for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags; }
bundles() { for n in menu till website; do ls backup/$n*.bundle >/dev/null && git -C old/$n.git bundle verify -q "$lab/$(ls -t backup/$n*.bundle | head -1)" || return 1; done; }
full() { for n in menu till website; do [ "$(git bundle list-heads "$(ls -t backup/$n*.bundle | head -1)" | grep -cE 'refs/(heads/(main|next)|tags/v1.0.0)$')" = 3 ] || return 1; done; }
bare() { for n in menu till website; do [ "$(git -C new/$n.git rev-parse --is-bare-repository)" = true ] || return 1; done; }
all() { for n in menu till website; do [ "$(refs new/$n.git | grep -cE 'heads/main|heads/next|tags/v1.0.0')" = 3 ] || return 1; done; }
moved() { [ "$(git -C menu remote get-url origin)" = "$lab/new/menu.git" ]; }
pushed() { [ "$(git -C new/menu.git rev-parse main)" = "$(git -C menu rev-parse main)" ] && [ "$(git -C new/menu.git rev-list --count main)" -ge 4 ]; }
locked() { c="$(mktemp -d)"; cp -r old/menu.git "$c/old.git"; git clone -q "$c/old.git" "$c/w" 2>/dev/null; ! git -C "$c/w" push -q origin main:refs/heads/check-$$ 2>/dev/null; r=$?; rm -rf "$c"; return $r; }
check "each repository has a good bundle in backup" bundles
check "the bundles contain all branches and tags" full
check "new has three bare repositories" bare
check "with all branches and tags" all
check "your clone uses the new server" moved
check "your new commit is on the new server" pushed
check "nobody can push to the old one any more" locked
report
