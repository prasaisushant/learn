# A tree of directories

`Dir` has a name, a size of its own (the files that lie directly in it), children, and knows its parent.

- `Dir::root(name, size) -> Rc<Dir>`
- `add(self: &Rc<Self>, name, size) -> Rc<Dir>`: creates a child, hangs it in, and gives it back
- `total(&self) -> u64`: own size plus everything below
- `path(&self) -> String`: from the root to here, `/var/log/nginx`. The root is called `/`.
- `grow(&self, by: u64)`: makes the own size larger, only with `&self`
- `Drop`: prints `gone: ` and the name

At the end, all directories must have disappeared. `log` survives its parents, because `main` still holds it. Then its path begins with `?`.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
