#!/usr/bin/env bash
# Tests the library on the PC, then runs the program on the emulated chip.
cd "$(dirname "$0")" || exit 1
(cd clock && cargo clippy -q --all-targets && cargo test -q) || exit 1
cd grinder && cargo build -q --release || exit 1
timeout 15 cargo run -q --release < /dev/null 2> /dev/null | diff - expected.txt && echo "the chip does what it should"
