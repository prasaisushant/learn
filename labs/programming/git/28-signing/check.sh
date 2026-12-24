#!/usr/bin/env bash
# Checks the demo lab of the lesson "Signed commits and supply chain".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/signing-lab/shop}" 2>/dev/null || { echo "No directory ${1:-$HOME/signing-lab/shop}. Run setup.sh first."; exit 1; }
format() { [ "$(git config gpg.format)" = ssh ]; }
auto() { [ "$(git config commit.gpgsign)" = true ]; }
list() { git show HEAD:.allowed_signers | grep -q '^you@example.com .*ssh-ed25519 '; }
file() { [ -n "$(git config gpg.ssh.allowedSignersFile)" ]; }
good() { [ "$(git log -1 --format=%G?)" = G ] && [ "$(git log --format=%s | wc -l)" -ge 2 ]; }
tag() { [ "$(git cat-file -t v1.0.0)" = tag ] && git verify-tag v1.0.0; }
private() { ! git grep -q 'PRIVATE KEY' $(git rev-list --all); }
check "signatures are made with SSH" format
check "every commit is signed automatically" auto
check ".allowed_signers is in the commit" list
check "Git knows the list" file
check "the newest commit has a good signature" good
check "the tag v1.0.0 is signed and good" tag
check "no private key in the repository" private
report
