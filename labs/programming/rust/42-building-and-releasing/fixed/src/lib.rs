//! Brings a new version of a program into operation, or leaves everything as it is.
//!
//! ```text
//! DIR/versions/1.4.0     the programs
//! DIR/current         -> versions/1.4.0
//! DIR/previous        -> versions/1.3.0
//! ```

use sha2::{Digest, Sha256};
use std::fs::{self, File, Permissions};
use std::io::{self, Read, Write};
use std::os::unix::fs::{PermissionsExt, symlink};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

#[derive(Debug)]
pub enum UpdateError {
    /// The bytes are not those that were announced.
    Checksum,
    /// The trial with `--version` did not work, and why.
    Trial(String),
    /// There is no earlier version to go back to.
    NothingBefore,
    Io(io::Error),
}

impl From<io::Error> for UpdateError {
    fn from(problem: io::Error) -> Self {
        UpdateError::Io(problem)
    }
}

pub struct Store {
    dir: PathBuf,
    /// How long the trial may take.
    patience: Duration,
}

pub fn checksum(program: &[u8]) -> String {
    let digest = Sha256::digest(program);
    digest.iter().map(|byte| format!("{byte:02x}")).collect()
}

impl Store {
    pub fn open(dir: &Path, patience: Duration) -> io::Result<Self> {
        fs::create_dir_all(dir.join("versions"))?;
        Ok(Store {
            dir: dir.into(),
            patience,
        })
    }

    /// The version that is in operation.
    pub fn current(&self) -> Option<String> {
        self.version_behind("current")
    }

    fn version_behind(&self, link: &str) -> Option<String> {
        let target = fs::read_link(self.dir.join(link)).ok()?;
        Some(target.file_name()?.to_str()?.to_string())
    }

    /// Checks, saves, tries out, and only then switches over.
    pub fn install(&self, version: &str, program: &[u8], sha256: &str) -> Result<(), UpdateError> {
        if checksum(program) != sha256 {
            return Err(UpdateError::Checksum);
        }
        let place = self.dir.join("versions").join(version);
        write_whole(&place, program)?;
        if let Err(why) = try_out(&place, version, self.patience) {
            fs::remove_file(&place)?;
            return Err(UpdateError::Trial(why));
        }
        if let Some(old) = self.current()
            && old != version
        {
            self.point("previous", &old)?;
        }
        self.point("current", version)?;
        Ok(())
    }

    /// Back to the version before.
    pub fn go_back(&self) -> Result<(), UpdateError> {
        let before = self
            .version_behind("previous")
            .ok_or(UpdateError::NothingBefore)?;
        self.point("current", &before)?;
        Ok(())
    }

    /// Lets a link point to a version. There is never a moment without a valid link.
    fn point(&self, link: &str, version: &str) -> io::Result<()> {
        let beside = self.dir.join(format!("{link}.new"));
        match fs::remove_file(&beside) {
            Err(e) if e.kind() != io::ErrorKind::NotFound => return Err(e),
            _ => {}
        }
        symlink(Path::new("versions").join(version), &beside)?;
        fs::rename(&beside, self.dir.join(link))
    }
}

/// Beside it first, then renamed. So nobody ever sees half a program.
fn write_whole(place: &Path, program: &[u8]) -> io::Result<()> {
    let beside = place.with_extension("part");
    let mut file = File::create(&beside)?;
    file.write_all(program)?;
    file.set_permissions(Permissions::from_mode(0o755))?;
    file.sync_all()?;
    drop(file);
    fs::rename(beside, place)
}

/// Runs `PROGRAM --version`. It must end in time, with 0, and name its version.
fn try_out(program: &Path, version: &str, patience: Duration) -> Result<(), String> {
    let mut child = Command::new(program)
        .arg("--version")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("does not start: {e}"))?;
    let result = wait_for(&mut child, patience);
    if result.is_err() {
        // It may have ended in the meantime. Then there is nothing to kill.
        let _ = child.kill();
        let _ = child.wait();
    }
    result?;
    let mut said = String::new();
    if let Some(out) = child.stdout.take() {
        out.take(1000)
            .read_to_string(&mut said)
            .map_err(|e| e.to_string())?;
    }
    if said.split_whitespace().any(|word| word == version) {
        Ok(())
    } else {
        Err(format!("says {said:?} instead of {version}"))
    }
}

fn wait_for(child: &mut Child, patience: Duration) -> Result<(), String> {
    let end = Instant::now() + patience;
    loop {
        match child.try_wait().map_err(|e| e.to_string())? {
            Some(status) if status.success() => return Ok(()),
            Some(status) => return Err(status.to_string()),
            None if Instant::now() >= end => return Err(format!("no end after {patience:?}")),
            None => std::thread::sleep(Duration::from_millis(5)),
        }
    }
}
