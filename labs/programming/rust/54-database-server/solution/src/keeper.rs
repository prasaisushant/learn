//! One thread owns all data. It alone reads and changes it, one request after the other.
use crate::resp::{self, Request};
use anyhow::{Context, bail};
use bytes::{Bytes, BytesMut};
use std::collections::HashMap;
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::path::Path;
use tokio::sync::{mpsc, oneshot};

/// Some requests of one guest, and the way back for all answers together.
pub struct Job {
    pub requests: Vec<Request>,
    pub answer: oneshot::Sender<Answer>,
}

pub struct Answer {
    pub bytes: Vec<u8>,
    /// For these there was no room any more. Please ask again when the bytes are gone.
    pub rest: Vec<Request>,
}

/// When so many bytes have been collected for one guest, it is enough for now.
const LARGE: usize = 1 << 20;

pub struct Keeper {
    data: HashMap<Bytes, Bytes>,
    log: File,
}

impl Keeper {
    pub fn open(path: &Path) -> anyhow::Result<Self> {
        let mut data = HashMap::new();
        if path.exists() {
            let mut buffer = BytesMut::from(fs::read(path)?.as_slice());
            let whole = buffer.len();
            loop {
                match resp::take(&mut buffer) {
                    Ok(Some(request)) => match request.as_slice() {
                        // `copy_from_slice`: otherwise each small key keeps the whole file in memory.
                        [name, key, value] if name == "SET" => {
                            data.insert(Bytes::copy_from_slice(key), Bytes::copy_from_slice(value));
                        }
                        [name, key] if name == "DEL" => drop(data.remove(key)),
                        _ => bail!("{}: unknown entry", path.display()),
                    },
                    Ok(None) => break, // the end, or torn off by a power cut
                    Err(error) => bail!(
                        "{} is damaged at byte {}: {}",
                        path.display(),
                        whole - buffer.len(),
                        error.0
                    ),
                }
            }
        }
        // A new file with only what is still valid, exchanged in one step.
        let new = path.with_extension("new");
        let mut bytes = vec![];
        for (key, value) in &data {
            resp::write_request(&mut bytes, &[b"SET", key, value]);
        }
        fs::write(&new, bytes)?;
        File::open(&new)?.sync_all()?;
        fs::rename(&new, path)?;
        let folder = path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        File::open(folder)?.sync_all()?;
        let log = OpenOptions::new().append(true).open(path)?;
        Ok(Keeper { data, log })
    }

    /// Runs until nobody can send any more.
    pub fn run(mut self, mut jobs: mpsc::Receiver<Job>) -> anyhow::Result<()> {
        let (mut group, mut log) = (vec![], vec![]);
        // Waits for one job, and takes along everything else that is already there.
        while jobs.blocking_recv_many(&mut group, 1000) > 0 {
            let mut answers = vec![];
            for job in group.drain(..) {
                let (mut bytes, mut requests) = (vec![], job.requests.into_iter());
                while bytes.len() < LARGE
                    && let Some(request) = requests.next()
                {
                    self.carry_out(&request, &mut bytes, &mut log);
                }
                answers.push((
                    job.answer,
                    Answer {
                        bytes,
                        rest: requests.collect(),
                    },
                ));
            }
            if !log.is_empty() {
                self.log.write_all(&log).context("writing the log")?;
                self.log.sync_data().context("syncing the log")?;
                log.clear();
            }
            // Only now may anybody hear about it.
            for (guest, answer) in answers {
                let _ = guest.send(answer); // the guest may have left
            }
        }
        Ok(())
    }

    fn carry_out(&mut self, request: &[Bytes], out: &mut Vec<u8>, log: &mut Vec<u8>) {
        let name = request[0].to_ascii_uppercase();
        match (name.as_slice(), &request[1..]) {
            (b"PING", []) => resp::write_ok(out, "PONG"),
            (b"GET", [key]) => resp::write_text(out, self.data.get(key).map(|value| &value[..])),
            (b"SET", [key, value]) => {
                self.set(key, Bytes::copy_from_slice(value), log);
                resp::write_ok(out, "OK");
            }
            (b"DEL", keys @ [_, ..]) => {
                let mut count = 0;
                for key in keys {
                    if self.data.remove(key).is_some() {
                        resp::write_request(log, &[b"DEL", key]);
                        count += 1;
                    }
                }
                resp::write_number(out, count);
            }
            (b"INCR", [key]) => {
                let old = self.data.get(key).map_or(Some(0), |value| {
                    str::from_utf8(value).ok()?.parse::<i64>().ok()
                });
                match old.and_then(|number| number.checked_add(1)) {
                    Some(new) => {
                        // In the log stands the result, not "one more". So it can be read twice.
                        self.set(key, new.to_string().into(), log);
                        resp::write_number(out, new);
                    }
                    None => resp::write_error(out, "value is not an integer or out of range"),
                }
            }
            (b"DBSIZE", []) => resp::write_number(out, self.data.len() as i64),
            (b"PING" | b"GET" | b"SET" | b"DEL" | b"INCR" | b"DBSIZE", _) => {
                resp::write_error(out, "wrong number of arguments");
            }
            _ => resp::write_error(out, "unknown command"),
        }
    }

    fn set(&mut self, key: &Bytes, value: Bytes, log: &mut Vec<u8>) {
        resp::write_request(log, &[b"SET", key, &value]);
        match self.data.get_mut(key) {
            Some(old) => *old = value,
            None => drop(self.data.insert(Bytes::copy_from_slice(key), value)),
        }
    }
}
