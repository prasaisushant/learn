//! The second half: furnishes the new world, locks the door, and becomes the program.

use crate::{Inside, files, lockdown};
use anyhow::Context;
use nix::unistd::sethostname;
use std::convert::Infallible;
use std::os::unix::process::CommandExt;
use std::process::Command;

pub fn start(inside: &Inside) -> anyhow::Result<Infallible> {
    // First the budget, so that it counts for everything that comes afterwards. 0 means: me.
    if let Some(cgroup) = &inside.cgroup {
        std::fs::write(cgroup.join("cgroup.procs"), "0").context("not accepted into the cgroup")?;
    }
    sethostname(&inside.name)?;
    files::prepare(&inside.image, &inside.folder)?;
    lockdown::lock().context("the door can't be locked")?;

    let error = Command::new(&inside.program[0])
        .args(&inside.program[1..])
        .env_clear()
        .env(
            "PATH",
            "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        )
        .env("HOME", "/root")
        .env("TERM", std::env::var_os("TERM").unwrap_or("xterm".into()))
        .exec(); // Comes back only if it has failed.
    Err(error).with_context(|| format!("{} can't be started", inside.program[0]))
}
