#!/usr/bin/env bash
# Builds the plugins, then tests the host.
cd "$(dirname "$0")" || exit 1
mkdir -p target/plugins
for plugin in plugins/*.rs; do
  rustc --edition 2024 --crate-type cdylib --target wasm32-unknown-unknown -C opt-level=s -C strip=symbols \
    -C panic=abort -o "target/plugins/$(basename "$plugin" .rs).wasm" "$plugin" || exit 1
done
cargo clippy -q --all-targets && cargo test -q
