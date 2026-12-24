//! Takes rights away that a program in a container does not need.

/// Root inside keeps only a few rights.
pub fn lock() -> anyhow::Result<()> {
    // TODO: capabilities, no_new_privs, seccomp.
    anyhow::bail!("lockdown::lock is still missing")
}
