# Three tools without a lock

Fill in `src/lib.rs`. All methods take `&self`. Use no `Mutex`. Write a comment with the reason beside each `Ordering`.

1. `IdMaker::next()` gives 1, 2, 3, ... Never the same number twice, no matter how many threads ask.

2. `Limiter::new(n)`, `allow(second) -> bool`: at most `n` calls per second get `true`. `second` is handed in, so that the tests need no clock. It only ever grows.
   Idea: second and counter belong together. So put both into **one** `AtomicU64`: the second in the upper 32 bits, the counter in the lower 32. `(second << 32) | count`, and back with `value >> 32` and `value as u32`.

3. `Winner::try_win()` gives `true` to exactly one caller, for ever.
   `Winner::publish(value)` and `Winner::value() -> Option<u32>`: the winner announces a number. Whoever sees `Some` must see the right number. Think of the parcel and the flag.
