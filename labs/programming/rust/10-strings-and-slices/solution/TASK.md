# Text for the web shop

Fill in the three functions in `src/main.rs`.

- `slug(name)`: a name for a web address. Small letters. Letters and digits stay (`char::is_alphanumeric`), everything else becomes `-`. Never two `-` in a row, none at the beginning or the end. An empty result becomes `item`.
- `mask(email)`: the first character, then `***`, then everything from the `@` on. Without an `@`, or with nothing before it, the result is `***`.
- `rises(week)`: on how many days were more cups sold than on the day before?

No input may cause a panic.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
