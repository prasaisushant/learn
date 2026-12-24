# From one drawer to three rooms

`src/main.rs` holds everything. Make a library `cafe` out of it, with a thin program.

- `src/price.rs`: `total`, and the private helper `round`
- `src/stock.rs`: `Stock` with private fields, `Shortage`
- `src/report.rs`: `line`, visible only inside of the crate (`pub(crate)`), and `report`
- `src/lib.rs`: the `mod` lines, and the entrance: from outside, exactly `cafe::Stock`, `cafe::Shortage`, `cafe::total` and `cafe::report` can be reached
- `src/main.rs`: only `main`
- Each test moves to the code it tests.
- `tests/outside.rs` is given. Remove the `/*` and `*/` in it when the library exists. It is a test that sees only the entrance.

After each step: `cargo test && cargo run -q | diff - expected.txt && echo "Same!"`
