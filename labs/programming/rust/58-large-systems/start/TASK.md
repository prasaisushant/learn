# When the whole gets ill

Four functions are empty.

- `src/budget.rs`, `may_repeat`: if there is at least 1 in the purse (check with `> 0.999`, because ten times 0.1 is not exactly 1), take 1 out and say `true`. Otherwise `false`.
- `src/breaker.rs`, `allows(now)`: closed, everybody may go. If the pause of `Open` or `Trying` is over, exactly one may go: the state becomes `Trying` with a new pause. Otherwise nobody.
- `src/breaker.rs`, `report(now, ok)`: a success closes, and the counter is 0 again. The 5th failure in a row interrupts for `PAUSE`, and so does a failure while trying. While it is open, a report changes nothing.
- `src/order.rs`, `write(order, old_readers)`: with `Both`. If old programs are still reading, then also the old fields: all drinks, joined with ` + `, and the sum as a decimal number.

Test: `cargo test`. Then look at the storms:

    cargo run --release --bin storm
    cargo run --release --bin printer
