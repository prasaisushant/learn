# The heating of the café

`src/lib.rs` works, but four mistakes have really happened with it:

1. `set(21, 5, ...)`: somebody wanted room 5 at 21 degrees. Room 21 does not exist, and nothing said so.
2. `set(5, 21, true, false)`: which of the two is `eco`, and which is `locked`? They were swapped for a week.
3. `set` was called before `connect`. The command went nowhere.
4. `set(5, 210, ...)`: 21.0 degrees, but without the point. Fortunately the fuse blew.

**Your work:** write `src/lib.rs` new. The first three mistakes must not compile any more. The fourth one must give an error where the number is created.

The names that the tests expect:

- `Room`, only from 1 to 12, and `Degrees`, only from 5 to 30. Both with `TryFrom<u32>` and `OutOfRange` as the error, which holds the bad number. Fields private.
- `Mode::Eco`, `Mode::Comfort`, and `Lock::Locked`, `Lock::Free`.
- `Heating::new()` gives a `Heating<Offline>`. `.connect()` turns it into a `Heating<Online>`. Only there is `set(&mut self, room: Room, degrees: Degrees, mode: Mode, lock: Lock)`.
- `log()` exists in both states and gives a `&[String]`.

The comment at the top of `solution/src/lib.rs` shows how to test that something does **not** compile: a documentation test with `compile_fail`.
