//! The first half: prepares the new world, and waits outside until the program has ended.

use crate::Run;
use crate::cgroup::Cgroup;
use anyhow::{Context, ensure};
use nix::sched::{CloneFlags, unshare};
use nix::sys::signal::{Signal, kill};
use nix::unistd::Pid;
use signal_hook::consts::{SIGCHLD, SIGHUP, SIGINT, SIGTERM};
use signal_hook::iterator::Signals;
use std::os::unix::process::ExitStatusExt;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};

pub fn run(run: &Run) -> anyhow::Result<ExitCode> {
    ensure!(
        nix::unistd::geteuid().is_root(),
        "please start it with sudo"
    );
    let image = run
        .image
        .canonicalize()
        .with_context(|| format!("no image at {}", run.image.display()))?;
    let id = format!("{}-{}", run.name, std::process::id());
    let cgroup = Cgroup::new(&id, run)?;
    let mut signals = Signals::new([SIGCHLD, SIGTERM, SIGINT, SIGHUP])?;

    // From here on, we have views of our own. The one for processes counts only for children.
    unshare(
        CloneFlags::CLONE_NEWPID
            | CloneFlags::CLONE_NEWUTS
            | CloneFlags::CLONE_NEWIPC
            | CloneFlags::CLONE_NEWNET,
    )
    .context("no new namespaces")?;
    let folder = Folder::new(&id)?;
    let mut command = Command::new("/proc/self/exe");
    command.arg("inside").arg("--name").arg(&run.name);
    if let Some(cgroup) = &cgroup {
        command.arg("--cgroup").arg(cgroup.path());
    }
    let mut child = command
        .arg(&image)
        .arg(&folder.0)
        .arg("--")
        .args(&run.program)
        .spawn()?;

    // Wait for the end, and pass on all other signals meanwhile. No second thread: the kernel
    // does not allow new ones after CLONE_NEWPID.
    let pid = Pid::from_raw(child.id().cast_signed());
    let status = loop {
        for signal in signals.wait() {
            if signal != SIGCHLD {
                let _ = kill(pid, Signal::try_from(signal).ok());
            }
        }
        if let Some(status) = child.try_wait()? {
            break status;
        }
    };
    let code = status
        .code()
        .or(status.signal().map(|signal| 128 + signal))
        .unwrap_or(1);
    if let Some(cgroup) = &cgroup
        && cgroup.killed_for_memory()
    {
        eprintln!(
            "mug: the kernel has ended it, more than {} memory",
            run.memory.as_deref().unwrap_or("?")
        );
    }
    Ok(ExitCode::from(code as u8))
}

/// An empty folder in which the file system is put together. It is removed when it is dropped.
struct Folder(PathBuf);

impl Folder {
    fn new(id: &str) -> std::io::Result<Self> {
        let path = Path::new("/run/mug").join(id);
        std::fs::create_dir_all(&path)?;
        Ok(Folder(path))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        // What was mounted in it has disappeared together with the namespace.
        let _ = std::fs::remove_dir(&self.0);
    }
}
