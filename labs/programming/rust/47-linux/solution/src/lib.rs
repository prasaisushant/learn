//! Runs a program with limits.

use nix::sys::resource::{Resource, getrlimit, setrlimit};
use nix::sys::signal::{Signal, killpg};
use nix::unistd::Pid;
use std::ffi::OsString;
use std::io;
use std::os::unix::process::{CommandExt, ExitStatusExt};
use std::process::{Child, Command, ExitStatus};
use std::time::{Duration, Instant};

pub const TIME_IS_UP: u8 = 124;

#[derive(Debug, Clone)]
pub struct Limits {
    /// How long the program may run.
    pub time: Option<Duration>,
    /// How long it may tidy up after SIGTERM.
    pub grace: Duration,
    /// How many descriptors it may have open.
    pub files: Option<u64>,
}

impl Default for Limits {
    fn default() -> Self {
        Limits {
            time: None,
            grace: Duration::from_secs(1),
            files: None,
        }
    }
}

/// Runs `program` (the first element) with its arguments, and gives back the exit code for the shell.
pub fn guard(limits: &Limits, program: &[OsString]) -> io::Result<u8> {
    if let Some(files) = limits.files {
        // Children inherit the limits. So we set it for ourselves.
        let (_, hard) = getrlimit(Resource::RLIMIT_NOFILE)?;
        let files = files.min(hard);
        setrlimit(Resource::RLIMIT_NOFILE, files, files)?;
    }

    // A process group of its own: so later we also reach the children of the program.
    let mut child = Command::new(&program[0])
        .args(&program[1..])
        .process_group(0)
        .spawn()?;
    let group = Pid::from_raw(child.id().cast_signed());

    let in_time = wait_until(&mut child, limits.time.map(|time| Instant::now() + time))?;
    let code = match in_time {
        Some(status) => shell_code(status),
        None => {
            send(group, Signal::SIGTERM)?;
            wait_until(&mut child, Some(Instant::now() + limits.grace))?;
            TIME_IS_UP
        }
    };
    // Whoever is still there now, is not wanted any more: the stubborn program itself,
    // or children that it has left behind.
    send(group, Signal::SIGKILL)?;
    child.wait()?;
    Ok(code)
}

/// Waits for the end, at most until `deadline`. `None`: it is still running.
fn wait_until(child: &mut Child, deadline: Option<Instant>) -> io::Result<Option<ExitStatus>> {
    let Some(deadline) = deadline else {
        return child.wait().map(Some);
    };
    loop {
        if let Some(status) = child.try_wait()? {
            return Ok(Some(status));
        }
        if Instant::now() >= deadline {
            return Ok(None);
        }
        std::thread::sleep(Duration::from_millis(10));
    }
}

/// Sends a signal to the whole group. It is all right if there is nobody left.
fn send(group: Pid, signal: Signal) -> io::Result<()> {
    match killpg(group, signal) {
        Ok(()) | Err(nix::errno::Errno::ESRCH) => Ok(()),
        Err(e) => Err(e.into()),
    }
}

/// Like the shell: the code, or 128 plus the signal.
pub fn shell_code(status: ExitStatus) -> u8 {
    match (status.code(), status.signal()) {
        (Some(code), _) => code as u8,
        (None, Some(signal)) => 128 + signal as u8,
        (None, None) => 1,
    }
}
