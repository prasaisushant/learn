# A wall with a window for the price list

`old/prices.c` is the price list by "R.". You do not change it. `build.rs` translates it and makes the declarations out of `old/prices.h`. In Rust, they are in the module `sys`.

Write the functions of `PriceList` in `src/lib.rs`. For each one, first read the comment in the header, and answer:

1. Which conditions does the C function have? They belong into the `SAFETY` comment.
2. Can the result be `NULL`, or an error code?
3. Who owns the memory that comes back? How long is it valid?

For `for_each`, you need the trick with `void *data` from the lesson.

The tests check at the end of each test that the C side has got back all of its memory. And `cargo clippy` demands a `SAFETY` comment above each `unsafe` block.
