# Tidy up the stock list

The program is right: its tests are green. But `./check.sh`, which does the same as a CI, stops at the first step that fails.

1. Run `./check.sh`. Read the message. Repair this one step. Run it again, until it says `all green`.
2. The behaviour must not change. The tests stay as they are.
3. `form_line` has eight values, and Clippy does not like it. But the order is that of a paper form, which we cannot change. So switch off this lint at this one function, with `#[expect(...)]` and a reason.
4. When all is green: what does `cargo doc --open` show for `Stock::take`?
