# The heart of a load balancer

Everything is there except three places in `src/pool.rs`:

- `Backend::report(ok)`: after 3 failures in a row (`FALL`) a backend is out, after 2 successes in a row (`RISE`) it is in again. `against` counts the reports in a row that contradict the present state. One report that fits the state sets it back to 0.
- `Lease`: `new` counts the backend up. When the lease disappears, on whatever way, it is counted down again.
- `Pool::pick(not)`: choose among the healthy backends, but never `not`. If nobody is healthy, choose among all (again without `not`). Take two at random, and of these the one with less to do. `None` only if nobody is left.

Test: `cargo test`. Begin with the tests in `src/pool.rs`.

Hint: `sample(&mut rand::rng(), 2)` on a slice or a `Vec` (trait `IndexedRandom`) gives an iterator with up to two different elements.
