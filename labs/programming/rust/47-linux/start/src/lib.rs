//! Runs a program with limits.

use std::ffi::OsString;
use std::io;
use std::process::{Command, ExitStatus};
use std::time::Duration;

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
    // TODO: so far without any limits.
    let _ = limits;
    let status = Command::new(&program[0]).args(&program[1..]).status()?;
    Ok(shell_code(status))
}

/// Like the shell: the code, or 128 plus the signal.
pub fn shell_code(status: ExitStatus) -> u8 {
    status.code().unwrap_or(1) as u8 // TODO: 128 plus the signal
}
