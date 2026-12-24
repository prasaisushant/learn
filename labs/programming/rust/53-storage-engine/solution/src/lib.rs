pub mod frame;
pub mod table;

use anyhow::{Context, ensure};
use frame::Entry;
use std::collections::BTreeMap;
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::iter::Peekable;
use std::path::{Path, PathBuf};
use table::Table;

type Memory = BTreeMap<Vec<u8>, Option<Vec<u8>>>;

pub struct Options {
    /// So many bytes are collected in memory before they become a table.
    pub memory: usize,
    /// So many tables are allowed before they are merged.
    pub tables: usize,
}

impl Default for Options {
    fn default() -> Self {
        Options {
            memory: 4 << 20,
            tables: 4,
        }
    }
}

pub struct Store {
    folder: PathBuf,
    options: Options,
    /// The newest entries, sorted. All of them are also in the log.
    memory: Memory,
    memory_bytes: usize,
    log: File,
    /// Newest first.
    tables: Vec<(u64, Table)>,
    /// The number that the next file gets.
    next: u64,
    /// After an error while writing, we do not know any more what is on the disk.
    broken: bool,
    _lock: File,
}

impl Store {
    pub fn open(folder: impl AsRef<Path>, options: Options) -> anyhow::Result<Self> {
        let folder = folder.as_ref().to_path_buf();
        fs::create_dir_all(&folder)?;
        let lock = File::create(folder.join("lock"))?;
        lock.try_lock()
            .context("somebody else has this store open")?;

        // The list says which files count: first the log, then the tables.
        let numbers: Vec<u64> = match fs::read_to_string(folder.join("list")) {
            Ok(text) => text
                .lines()
                .map(str::parse)
                .collect::<Result<_, _>>()
                .context("the list is damaged")?,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                File::create(folder.join("1.log"))?;
                write_list(&folder, &[1])?;
                vec![1]
            }
            Err(error) => return Err(error.into()),
        };
        let (&log_number, tables) = numbers.split_first().context("the list is empty")?;
        remove_others(&folder, log_number, tables)?;

        let mut tables_open = vec![];
        for &number in tables {
            tables_open.push((
                number,
                Table::open(&folder.join(format!("{number}.table")))?,
            ));
        }
        let (log, memory) = replay(&folder.join(format!("{log_number}.log")))?;
        let memory_bytes = memory.iter().map(|(k, v)| size(k, v.as_deref())).sum();
        let next = numbers.iter().max().unwrap_or(&0) + 1;
        Ok(Store {
            folder,
            options,
            memory,
            memory_bytes,
            log,
            tables: tables_open,
            next,
            broken: false,
            _lock: lock,
        })
    }

    pub fn put(&mut self, key: &[u8], value: &[u8]) -> anyhow::Result<()> {
        self.write(&[(key, Some(value))])
    }

    pub fn delete(&mut self, key: &[u8]) -> anyhow::Result<()> {
        self.write(&[(key, None)])
    }

    /// All changes or none. When this returns Ok, they survive a power cut.
    pub fn write(&mut self, changes: &[(&[u8], Option<&[u8]>)]) -> anyhow::Result<()> {
        ensure!(
            !self.broken,
            "an earlier write has failed, please open the store again"
        );
        let mut contents = vec![];
        for (key, value) in changes {
            frame::put_entry(&mut contents, key, *value);
        }
        self.broken = true;
        self.log
            .write_all(&frame::wrap(&contents))
            .context("writing the log")?;
        self.log.sync_data().context("syncing the log")?;
        for (key, value) in changes {
            self.memory_bytes += size(key, *value);
            self.memory.insert(key.to_vec(), value.map(<[u8]>::to_vec));
        }
        if self.memory_bytes >= self.options.memory {
            self.flush()?;
        }
        if self.tables.len() > self.options.tables {
            self.merge()?;
        }
        self.broken = false;
        Ok(())
    }

    /// Asks the newest place first. The first answer counts, also if it is "deleted".
    pub fn get(&self, key: &[u8]) -> anyhow::Result<Option<Vec<u8>>> {
        if let Some(value) = self.memory.get(key) {
            return Ok(value.clone());
        }
        for (number, table) in &self.tables {
            if let Some(value) = table.get(key).with_context(|| format!("table {number}"))? {
                return Ok(value);
            }
        }
        Ok(None)
    }

    /// All entries from this key on, in order.
    pub fn from<'a>(
        &'a self,
        key: &'a [u8],
    ) -> impl Iterator<Item = anyhow::Result<(Vec<u8>, Vec<u8>)>> + 'a {
        let memory = self
            .memory
            .range(key.to_vec()..)
            .map(|(k, v)| Ok((k.clone(), v.clone())));
        let mut sources: Vec<Source> = vec![(Box::new(memory) as Boxed).peekable()];
        sources.extend(
            self.tables
                .iter()
                .map(|(_, table)| (Box::new(table.from(key)) as Boxed).peekable()),
        );
        Merge { sources }.filter_map(|entry| entry.map(|(k, v)| Some((k, v?))).transpose())
    }

    pub fn files(&self) -> usize {
        self.tables.len()
    }

    /// The memory becomes a table, and a new, empty log begins.
    fn flush(&mut self) -> anyhow::Result<()> {
        let (table_number, log_number) = (self.next, self.next + 1);
        self.next += 2;
        let entries = std::mem::take(&mut self.memory).into_iter().map(Ok);
        let table = table::write(&self.path(table_number, "table"), entries)?;
        self.tables.insert(0, (table_number, table));
        self.memory_bytes = 0;
        self.log = File::create(self.path(log_number, "log"))?;
        self.switch_to(log_number)
    }

    /// All tables become one. Old values and deleted keys disappear.
    fn merge(&mut self) -> anyhow::Result<()> {
        let (table_number, log_number) = (self.next, self.next + 1);
        self.next += 2;
        let sources = self
            .tables
            .iter()
            .map(|(_, table)| (Box::new(table.from(b"")) as Boxed).peekable())
            .collect();
        // Nothing older is left in which a deleted key could still be. So its tombstone can go too.
        let alive = Merge { sources }.filter(|entry| !matches!(entry, Ok((_, None))));
        let table = table::write(&self.path(table_number, "table"), alive)?;
        self.tables = vec![(table_number, table)];
        // The memory is empty, because we merge only directly after a flush.
        self.log = File::create(self.path(log_number, "log"))?;
        self.switch_to(log_number)
    }

    fn switch_to(&mut self, log_number: u64) -> anyhow::Result<()> {
        let tables: Vec<u64> = self.tables.iter().map(|(number, _)| *number).collect();
        let numbers: Vec<u64> = [log_number]
            .into_iter()
            .chain(tables.iter().copied())
            .collect();
        write_list(&self.folder, &numbers)?;
        remove_others(&self.folder, log_number, &tables)
    }

    fn path(&self, number: u64, kind: &str) -> PathBuf {
        self.folder.join(format!("{number}.{kind}"))
    }
}

type Boxed<'a> = Box<dyn Iterator<Item = anyhow::Result<Entry>> + 'a>;
type Source<'a> = Peekable<Boxed<'a>>;

/// Puts sorted sources together into one. If several know a key, the first source counts.
struct Merge<'a> {
    sources: Vec<Source<'a>>,
}

impl Iterator for Merge<'_> {
    type Item = anyhow::Result<Entry>;

    fn next(&mut self) -> Option<Self::Item> {
        let mut smallest: Option<Vec<u8>> = None;
        for source in &mut self.sources {
            match source.peek() {
                Some(Err(_)) => return source.next(),
                Some(Ok((key, _))) if smallest.as_ref().is_none_or(|s| key < s) => {
                    smallest = Some(key.clone())
                }
                _ => {}
            }
        }
        let key = smallest?;
        let mut result = None;
        for source in &mut self.sources {
            let entry = source.next_if(|entry| matches!(entry, Ok((k, _)) if *k == key));
            result = result.or(entry);
        }
        result
    }
}

fn size(key: &[u8], value: Option<&[u8]>) -> usize {
    key.len() + value.map_or(0, <[u8]>::len) + 64
}

/// Reads the log up to the first frame that is not complete, and cuts off the rest.
fn replay(path: &Path) -> anyhow::Result<(File, Memory)> {
    let bytes = fs::read(path).with_context(|| format!("{} is missing", path.display()))?;
    let (mut rest, mut memory) = (bytes.as_slice(), BTreeMap::new());
    while let Some((contents, after)) = frame::unwrap(rest) {
        memory.extend(frame::entries(contents)?);
        rest = after;
    }
    let log = OpenOptions::new().append(true).open(path)?;
    if !rest.is_empty() {
        log.set_len((bytes.len() - rest.len()) as u64)?;
        log.sync_all()?;
    }
    Ok((log, memory))
}

/// Exchanges the list in one step: there is always either the old one or the new one.
fn write_list(folder: &Path, numbers: &[u64]) -> anyhow::Result<()> {
    let text: String = numbers.iter().map(|number| format!("{number}\n")).collect();
    let mut file = File::create(folder.join("list.new"))?;
    file.write_all(text.as_bytes())?;
    file.sync_all()?;
    // The names of files are the contents of the folder. They have to be synced as well:
    // first that the new files exist, then that the list names them.
    File::open(folder)?.sync_all()?;
    fs::rename(folder.join("list.new"), folder.join("list"))?;
    File::open(folder)?.sync_all()?;
    Ok(())
}

/// What is not in the list is left over from a crash, or is no longer needed.
fn remove_others(folder: &Path, log: u64, tables: &[u64]) -> anyhow::Result<()> {
    for file in fs::read_dir(folder)? {
        let path = file?.path();
        let number = path
            .file_stem()
            .and_then(|s| s.to_str())
            .and_then(|s| s.parse().ok());
        let needed = match (path.extension().and_then(|e| e.to_str()), number) {
            (Some("log"), Some(number)) => number == log,
            (Some("table"), Some(number)) => tables.contains(&number),
            _ => true,
        };
        if !needed {
            fs::remove_file(path)?;
        }
    }
    Ok(())
}
