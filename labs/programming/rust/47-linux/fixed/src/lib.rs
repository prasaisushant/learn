//! Keeps a group of workers alive. On SIGCHLD, the main loop calls `look_after`.

use nix::sys::wait::{WaitPidFlag, WaitStatus, waitpid};
use nix::unistd::Pid;
use std::collections::HashMap;
use std::io;
use std::process::Command;

#[derive(Default)]
pub struct Supervisor {
    /// The running workers: process number and name.
    running: HashMap<Pid, String>,
    /// How often each worker had to be started again.
    pub restarts: HashMap<String, u32>,
}

impl Supervisor {
    /// Starts a worker. `script` is what the shell carries out.
    pub fn start(&mut self, name: &str, script: &str) -> io::Result<Pid> {
        let child = Command::new("sh").args(["-c", script]).spawn()?;
        let pid = Pid::from_raw(child.id().cast_signed());
        self.running.insert(pid, name.to_string());
        Ok(pid)
    }

    pub fn running(&self) -> usize {
        self.running.len()
    }

    /// SIGCHLD has arrived: at least one worker has ended. Crashed ones are started again.
    pub fn look_after(&mut self) -> io::Result<()> {
        // Several children, perhaps only one signal. So ask until nobody is left.
        loop {
            match waitpid(None, Some(WaitPidFlag::WNOHANG)) {
                Ok(WaitStatus::Exited(pid, 0)) => {
                    self.running.remove(&pid);
                }
                Ok(WaitStatus::Exited(pid, _) | WaitStatus::Signaled(pid, _, _)) => {
                    self.restart(pid)?
                }
                Ok(WaitStatus::StillAlive) | Err(nix::errno::Errno::ECHILD) => return Ok(()),
                Ok(_) => {}
                Err(e) => return Err(e.into()),
            }
        }
    }

    fn restart(&mut self, pid: Pid) -> io::Result<()> {
        let Some(name) = self.running.remove(&pid) else {
            return Ok(());
        };
        *self.restarts.entry(name.clone()).or_default() += 1;
        self.start(&name, "sleep 30")?;
        Ok(())
    }
}

impl Drop for Supervisor {
    fn drop(&mut self) {
        for &pid in self.running.keys() {
            let _ = nix::sys::signal::kill(pid, nix::sys::signal::Signal::SIGKILL);
            let _ = waitpid(pid, None);
        }
    }
}
