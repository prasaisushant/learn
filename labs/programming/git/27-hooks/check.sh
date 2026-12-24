#!/usr/bin/env bash
# Checks the demo lab of the lesson "Hooks". It tries everything out in copies.
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/hooks-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
copy="$(mktemp -d)"
trap 'rm -rf "$copy"' EXIT
cp -r server.git "$copy/server.git"
# By default, a server refuses to delete the branch of its HEAD. Switch this off in the copy, so that only the hook counts.
git -C "$copy/server.git" config receive.denyDeleteCurrent ignore
export GIT_AUTHOR_NAME=Check GIT_AUTHOR_EMAIL=check@example.com GIT_COMMITTER_NAME=Check GIT_COMMITTER_EMAIL=check@example.com
git clone -q "$copy/server.git" "$copy/new" 2> /dev/null
cd "$copy/new" || exit 1
git config core.hooksPath .githooks
start="$(git rev-parse HEAD)"
back() { git reset -q --hard "$start"; git clean -fdq; }
try() { git add -A && git commit -q -m "$1"; }
versioned() { [ "$(git ls-files -s .githooks/pre-commit .githooks/commit-msg | grep -c ^100755)" = 2 ]; }
path() { [ "$(git -C "$lab/shop" config core.hooksPath)" = .githooks ]; }
bad() { printf 'if then (\n' > bad.sh; ! try "Add a script"; r=$?; back; return $r; }
half() { printf 'if then (\n' > half.sh; git add half.sh; echo 'echo fine' > half.sh; ! git commit -q -m "Add a script"; r=$?; back; return $r; }
fine() { echo 'echo fine' > good.sh; try "Add a good script"; r=$?; back; return $r; }
long() { echo x >> menu.txt; ! try "$(printf 'x%.0s' $(seq 73))"; r=$?; back; return $r; }
big() { head -c 6000000 /dev/urandom > big.bin; git add big.bin; git commit -q --no-verify -m "Add a big file"; ! git push -q origin HEAD:refs/heads/big; r=$?; back; return $r; }
force() { git commit -q --no-verify --amend --allow-empty -m "Rewritten"; ! git push -q --force origin HEAD:refs/heads/main; r=$?; back; return $r; }
delete() { git push -q origin :refs/heads/main; [ "$?" != 0 ] && git ls-remote --exit-code -q origin refs/heads/main; r=$?; back; return $r; }
small() { echo ok >> menu.txt; git commit -q --no-verify -am "Small change"; git push -q origin HEAD:refs/heads/main; r=$?; back; return $r; }
check "both hooks are in .githooks in the commit, and executable" versioned
check "your clone uses .githooks" path
check "pre-commit refuses a script with a syntax error" bad
check "pre-commit looks at the index, not at the folder" half
check "pre-commit lets a good script pass" fine
check "commit-msg refuses a first line with more than 72 characters" long
check "the server refuses a file larger than 5 MB, also with --no-verify" big
check "the server refuses a force push to main" force
check "the server refuses to delete main" delete
check "the server accepts a normal push" small
report
