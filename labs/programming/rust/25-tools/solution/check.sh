#!/usr/bin/env bash
# Does what a CI does: stops at the first step that fails.
set -euo pipefail
cd "$(dirname "$0")"

step() {
    echo "== $*"
    "$@"
}

step cargo check -q --locked
step cargo fmt --check
step cargo clippy -q --all-targets --locked -- -D warnings
step cargo test -q --locked
RUSTDOCFLAGS="-D warnings" step cargo doc -q --no-deps --locked
echo "all green"
