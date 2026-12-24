# starts: who starts what?

The ordinary part (`starts`) is finished: it loads the kernel part and reads the maps. Look at it first. The names of the program and of the maps must be the same on both sides.

Write the kernel part in `starts-ebpf/src/main.rs`:

1. The function `started` hangs on the tracepoint `sched_process_exec`. It runs in the new program, just before its first instruction. `bpf_get_current_comm()` already gives the new name, `bpf_get_current_pid_tgid() >> 32` the process number.
2. For each start, send a `Start` (from `starts-common`) through the ring buffer `STARTS`: reserve a place, `write`, `submit`. If there is no place, go on without a message.
3. Count each name in `COUNTS`. It is a `PerCpuHashMap`, so every core has its own value, and `+= 1` is safe.

Run `cargo test`. The settings in `.cargo/config.toml` start the tests with `sudo`. Afterwards, try `cargo run`, and open a second terminal: how many programs does a single new shell start?

If the verifier refuses your program, read its message from the bottom up.
