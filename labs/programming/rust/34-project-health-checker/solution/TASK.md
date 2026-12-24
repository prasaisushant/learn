# A health checker

The skeleton compiles, but the interesting functions are missing. Look for `todo!`. The tests are ready.

1. `src/state.rs`: `State::add`. Then `cargo test state`.
2. `src/config.rs`: `parse_line`. Then `cargo test config`.
3. `src/check.rs`: `check`, one attempt, never longer than `limit`. Then `cargo test --test service single`.
4. `src/watch.rs`: `watch_one` and `collect`. Then `cargo test --test service`.
5. `src/page.rs`: `answer`. Then `cargo test`.
6. Write a `watch.conf`, and let it run: `cargo run -q -- watch.conf 127.0.0.1:8100`.
