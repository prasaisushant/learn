# A store that survives a power cut

Everything is there except three places:

- `src/frame.rs`, `unwrap(bytes)`: a frame is a checksum (4 bytes, little endian), the length of the contents (4 bytes, little endian), and the contents. The checksum covers the length and the contents. Give back the contents and what comes after the frame. `None` if there are too few bytes, or if the checksum is wrong. Never panic, whatever the bytes are.
- `src/lib.rs`, `replay(path)`: read frame after frame, and put their entries into the memory (`frame::entries`). Stop at the first one that is not whole. If something is left over, cut it off the file, and sync the file. Give back the log, opened for appending, and the memory.
- `src/lib.rs`, `Merge::next`: the sources are sorted, the newest one comes first. Give back the entry with the smallest key. If several sources know this key, the first one counts, and all of them go one further. An error from a source is passed on.

Test: `cargo test`. Begin with `a_torn_log_gives_whole_writes_only`.

Hints: `split_first_chunk::<4>()`, `get(..n)`, `Peekable::peek`, `Peekable::next_if`.
