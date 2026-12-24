//! The second half: furnishes the new world, locks the door, and becomes the program.

use crate::{Inside, files, lockdown};
use std::convert::Infallible;

pub fn start(inside: &Inside) -> anyhow::Result<Infallible> {
    // TODO: cgroup, name, file system, lock the door, and `exec` the program.
    let _ = (inside, files::prepare, lockdown::lock);
    anyhow::bail!("inside::start is still missing")
}
