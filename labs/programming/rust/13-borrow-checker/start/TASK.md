# The hospital

Ten patients, each with one borrow error. Take them one after the other.

1. In `src/main.rs`, one patient is switched on. `cargo check` shows its error.
2. Write three lines at the top of the file: Story, Owner, Repair.
3. Repair it. Do not change what the function gives back.
4. Switch on the next patient: remove `//` in two places of `src/main.rs`.

Rules: at most two `clone` or `cloned` in all files, no `unsafe`, no `Rc`.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
