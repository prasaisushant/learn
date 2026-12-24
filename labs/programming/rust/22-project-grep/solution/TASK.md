# mgrep

The lesson describes the six steps. In `src/main.rs`, the types, the signatures and the tests are there, and the bodies are `todo!()`.

1. `Options::matches`
2. `Options::parse`
3. `search`
4. `walk`
5. `run`
6. the race against `grep`

After each step: `cargo test`. The number of green tests grows.
When all are green, try it by hand: `cargo run -q -- -rn pause notes; echo $?`
