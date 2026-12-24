# A log analyser

The skeleton compiles, but the interesting functions are missing. Look for `todo!`. The tests are ready.

1. `cargo run -q --release --example generate -- 2000000 > access.log` makes a log for practising.
2. `src/entry.rs`: `Entry::parse`. Then `cargo test entry`.
3. `src/histogram.rs`: `index`, `upper` and `percentile`. Then `cargo test histogram`.
4. `src/top.rs`: `add`. Then `cargo test top`.
5. `src/summary.rs`: `read`. Then `cargo test`.
6. `cargo run -q --release -- access.log`. What happened in the night?

The page of the course explains the ideas behind steps 3 and 4.
