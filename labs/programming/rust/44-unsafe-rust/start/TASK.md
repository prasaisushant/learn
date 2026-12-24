# A ring buffer

A queue with a fixed number of places. It never fetches memory from the heap. If it is full, the oldest element makes room.

    places:   [ Zoë | --- | Ben | Emil ]      start = 2, length = 3
                 the third                     first: Ben, then Emil, then Zoë

`MaybeUninit<T>` is a place that is perhaps empty. You need:

- `place.write(value)`: puts something in. Is safe, but does **not** drop what was in it before.
- `unsafe { place.assume_init_read() }`: copies the value out. After that, the place must count as empty.
- `unsafe { place.assume_init_ref() }`: a reference to the value.
- An array of `MaybeUninit` never drops its contents by itself. So you need `Drop`.

1. Fill in the functions in `src/lib.rs`. The invariants above the type tell you what must always be true.
2. Above every `unsafe` block belongs a comment `// SAFETY: ...` that refers to the invariants. `cargo clippy` demands it.
3. `cargo test`, and then `cargo +nightly miri test`.
