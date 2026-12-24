//! The first half: prepares the new world, and waits outside until the program has ended.

use crate::Run;
use std::process::ExitCode;

pub fn run(run: &Run) -> anyhow::Result<ExitCode> {
    // TODO: 1. The image must exist, and we must be root.
    //       2. `Cgroup::new`, if limits are wanted.
    //       3. `unshare`: processes, name, IPC, network.
    //       4. Start /proc/self/exe with `inside`, wait, pass on signals.
    let _ = (
        run,
        crate::cgroup::Cgroup::new,
        crate::cgroup::Cgroup::path,
        crate::cgroup::Cgroup::killed_for_memory,
    );
    anyhow::bail!("outside::run is still missing")
}
