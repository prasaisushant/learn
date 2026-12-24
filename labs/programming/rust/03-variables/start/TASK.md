# One name for one thing

`src/main.rs` is a part of the old program, translated word by word. The variable `t` is a temperature, a sum and the tip.

- Give each thing its own name.
- The numbers 95 (hottest allowed water) and 350 (price of a coffee in cents) become constants.
- In the end, exactly one `mut` is left: the sum changes when the tip is added.
- Check: `cargo run -q | diff - expected.txt && echo "Same!"`, then `cargo clippy`.
