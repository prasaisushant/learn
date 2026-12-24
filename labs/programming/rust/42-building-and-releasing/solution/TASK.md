# An updater that cannot leave a mess

    DIR/versions/1.4.0     the programs
    DIR/current         -> versions/1.4.0
    DIR/previous        -> versions/1.3.0

`Store::install(version, program, sha256)`:

1. Compares the checksum. Wrong: `UpdateError::Checksum`, and nothing has changed.
2. Saves the program under `versions/VERSION`, executable (`0o755`). Nobody may ever see half a file: write beside it, then rename.
3. Tries it out: `PROGRAM --version` must end within `patience`, with exit code 0, and its output must contain the version as a word. Otherwise the file is deleted again: `UpdateError::Trial` with the reason.
4. Only then: `previous` points to the version so far, `current` to the new one.

`go_back()`: `current` points to the version behind `previous`.

There must be a valid `current` at **every** moment, even if the power goes out in the middle. Hint: `std::os::unix::fs::symlink` and `fs::rename`.

For the trial with a time limit: `spawn`, then `try_wait` again and again with a short pause. After `kill` comes `wait`.
