//! The budget: memory, processes, processor time (cgroup version 2).

use crate::Run;
use anyhow::{Context, ensure};
use std::path::{Path, PathBuf};

const TOP: &str = "/sys/fs/cgroup";

/// A cgroup of our own. It is removed when it is dropped.
pub struct Cgroup {
    path: PathBuf,
}

impl Cgroup {
    /// `None` if no limits are wanted.
    pub fn new(id: &str, run: &Run) -> anyhow::Result<Option<Self>> {
        if run.memory.is_none() && run.pids.is_none() && run.cpus.is_none() {
            return Ok(None);
        }
        let top = Path::new(TOP);
        ensure!(
            top.join("cgroup.controllers").exists(),
            "limits need cgroup version 2 at {TOP}"
        );
        std::fs::write(top.join("cgroup.subtree_control"), "+memory +pids +cpu")?;

        let cgroup = Cgroup { path: top.join(id) };
        std::fs::create_dir(&cgroup.path)?;
        if let Some(memory) = &run.memory {
            cgroup.set("memory.max", memory)?;
            cgroup.set("memory.swap.max", "0")?; // Otherwise it would move to the disk instead.
        }
        if let Some(pids) = run.pids {
            cgroup.set("pids.max", &pids.to_string())?;
        }
        if let Some(cpus) = run.cpus {
            // So many microseconds in each section of 100 milliseconds.
            cgroup.set("cpu.max", &format!("{} 100000", (cpus * 100_000.0) as u64))?;
        }
        Ok(Some(cgroup))
    }

    fn set(&self, file: &str, value: &str) -> anyhow::Result<()> {
        std::fs::write(self.path.join(file), value)
            .with_context(|| format!("{file}: {value} was not accepted"))
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Has the kernel had to end somebody because of too much memory?
    pub fn killed_for_memory(&self) -> bool {
        let events = std::fs::read_to_string(self.path.join("memory.events")).unwrap_or_default();
        events.lines().any(|line| {
            line.strip_prefix("oom_kill ")
                .is_some_and(|count| count != "0")
        })
    }
}

impl Drop for Cgroup {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir(&self.path);
    }
}
