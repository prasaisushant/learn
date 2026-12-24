# The bell board

`Bus` connects names of events with closures.

- `Bus::new()`
- `on(&mut self, name: &str, action: ...)`: registers a closure that gets a `u32`. There may be several for one name. They are called in the order in which they were registered.
- `once(&mut self, name: &str, action: ...)`: the same, but it is called at most one time.
- `emit(&mut self, name: &str, value: u32) -> usize`: calls all closures of this name and gives their number.

The closures may borrow something from outside, so `Bus` needs a lifetime: `Bus<'a>`, as in the `Watcher` of the lesson.

Hint for `once`: an `Option<Box<dyn FnOnce(u32) + 'a>>`, and `take()`.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
