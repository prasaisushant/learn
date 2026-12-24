# mug: a container starter

Build it step by step with the page "Project: a container starter". The command line (`src/main.rs`), the budget (`src/cgroup.rs`) and the tests are finished. You write:

1. `src/outside.rs`: namespaces, start the second half, wait, pass on signals.
2. `src/files.rs`: the layers, `/proc`, `/dev`, `/tmp`, and the new root.
3. `src/inside.rs`: the order of the steps, and `exec`.
4. `src/lockdown.rs`: capabilities, `no_new_privs`, seccomp.

Work in a virtual machine if you have one. A mistake with `mount` or `hostname` outside of a namespace concerns your whole computer. So always do `unshare` first.

`cargo test` runs the tests with `sudo`. They need `sudo apt install busybox-static`. The test for the limits needs cgroup version 2, which every current Ubuntu has.
