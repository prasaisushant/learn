# guard: a program with limits

    guard --time 2 --grace 1 --files 64 -- PROGRAM ARGUMENTS

Reading the arguments is done (`src/main.rs`). Write `guard` in `src/lib.rs`:

1. Limit the open files, if it is asked for: `setrlimit` for ourselves, the child inherits it.
2. Start the program in a **process group of its own**: `.process_group(0)` (from `CommandExt`). Then the number of the group is the number of the child, and `killpg` reaches everybody in it.
3. Wait, but at most for `limits.time`. The simplest way: `try_wait` in a loop, with a short sleep.
4. If the time is up: SIGTERM to the group. Then wait at most for `limits.grace`. If the program ends earlier, do not wait any longer.
5. In every case at the end: SIGKILL to the group. So nobody stays behind. If there is nobody left, `killpg` gives `ESRCH`, and that is all right.
6. The result: 124 if the time was up. Otherwise the code of the program, or 128 plus the signal.

`cargo test` starts real programs. Afterwards, look at your work with `strace -f -e trace=process,kill ./target/debug/guard --time 1 -- sleep 5`.
