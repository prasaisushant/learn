# The access log, without copies

`src/main.rs` reads lines such as `10.0.0.7 GET /menu 200`. All structs and functions give views into the text. The lifetimes are missing.

- `Hit`: one line, taken apart.
- `parse(line)`: a line into a `Hit`, or `None`.
- `find_status(log, status)`: the first line with this status.
- `longer_path(a, b)`: the longer of two paths.
- `Log::newest(&self)`: the last line. The result looks into the text, not into the `Log`: it must still be usable when the `Log` is gone.

Rules: no `clone`, no `String` in a struct, no `'static`. Write only the connections that are true.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
