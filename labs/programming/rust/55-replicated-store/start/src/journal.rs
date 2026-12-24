use crate::raft::{Change, Saved};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;

/// One change per line, as JSON. Reading means: do everything once more.
pub struct Journal(File);

impl Journal {
    pub fn open(path: &Path) -> anyhow::Result<(Self, Saved)> {
        let mut file = OpenOptions::new().read(true).append(true).create(true).open(path)?;
        let (mut text, mut saved, mut good) = (String::new(), Saved::default(), 0);
        file.read_to_string(&mut text)?;
        for line in text.split_inclusive('\n') {
            if !line.ends_with('\n') {
                break; // torn off by a power cut
            }
            saved.apply(serde_json::from_str(line)?);
            good += line.len();
        }
        file.set_len(good as u64)?;
        file.sync_all()?;
        Ok((Journal(file), saved))
    }

    pub fn save(&mut self, change: &Change) -> anyhow::Result<()> {
        let mut line = serde_json::to_vec(change)?;
        line.push(b'\n');
        self.0.write_all(&line)?;
        self.0.sync_data()?;
        Ok(())
    }
}
