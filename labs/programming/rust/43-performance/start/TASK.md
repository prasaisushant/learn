# The ten best customers

The log has one line per sale: `DATE;NAME;CENTS`. Wanted: the customers with the largest sums, the largest first. With the same sum, the name decides.

`src/slow.rs` is correct, but slow. Do not change it. Write `src/quick.rs`:

1. **Guess first.** Write down where you think the time goes.
2. Then measure: `cargo run --release`, and `perf record -g target/release/performance`.
3. Improve one thing after the other, and measure after each one. The order that is worth it: the search through the list, the copies of the lines, the copies of the names. At the very end, four threads (`std::thread::scope`).
4. `cargo test` compares both versions, also with damaged lines, and counts: at most 100 allocations for 100,000 lines.

The goal: at least 5 times quicker. Damaged lines are skipped, as in `slow.rs`. Customers choose their names themselves, so keep the `HashMap` of the standard library (you remember why).
