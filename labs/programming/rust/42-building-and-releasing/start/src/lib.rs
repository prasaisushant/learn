//! Brings a new version of a program into operation, or leaves everything as it is.
//!
//! ```text
//! DIR/versions/1.4.0     the programs
//! DIR/current         -> versions/1.4.0
//! DIR/previous        -> versions/1.3.0
//! ```

use sha2::{Digest, Sha256};
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::time::Duration;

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
        todo!(
            "{version} {} {sha256} {:?} {:?}",
            program.len(),
            self.dir,
            self.patience
        )
    }

    /// Back to the version before.
    pub fn go_back(&self) -> Result<(), UpdateError> {
        todo!()
    }

    // TODO: let a link point to a version, without a moment in between
}
