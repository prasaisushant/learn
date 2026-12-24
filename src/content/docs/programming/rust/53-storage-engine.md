---
title: "A storage engine"
description: Build cellar, a key-value store that survives a power cut. A log with checksums, memory, sorted tables, filters, merging, and tests that cut off the file at every single byte.
sidebar:
  label: A storage engine
  order: 53
---

*Tested with Rust 1.100.1 (edition 2024) on Ubuntu 24.04. Time: about 3.5 hours with the lab.*

```story
Two minutes of darkness, then the light is on again. Lena stands at the till and scrolls. The last order is from 23:46.
"There were eighty people here between 23:46 and midnight!" "And the program said `Ok`?", asks Emil. "Every time." "Then `Ok` did not mean what you think."
He takes a slip of paper, writes "2 coffees" on it, and holds it up. "I have written it down. Is it safe?" "Of course." He opens his fingers. The slip sails to the floor, under the counter, behind Bruna.
"I have **written** it. I haven't **filed** it."
```

```guess
? A program calls `file.write_all(..)`, it returns `Ok`, and one second later the power fails. Where are the bytes?
- On the disk, Ok is Ok
+ Probably nowhere: they were only in the memory of the kernel
- In the memory of the program
! The kernel collects writes and brings them to the disk later, often only after up to 30 seconds. If the *program* crashes, that is no problem. If the *power* fails, they are gone. Only `sync_data` makes sure.
```

## The basics first

### A list that only grows

What is the simplest store for "key → value" that survives a restart? A file to which you only **append**. And in memory, a map that says **where** in the file the newest value is:

```bash
cargo new diary -q
cd diary
```

```rust title="src/main.rs"
use std::collections::HashMap;
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::os::unix::fs::FileExt;

struct Diary {
    file: File,
    end: u64,
    /// Key -> place and length of the newest value.
    places: HashMap<String, (u64, usize)>,
}

impl Diary {
    fn open(path: &str) -> std::io::Result<Self> {
        let mut file = OpenOptions::new().read(true).append(true).create(true).open(path)?;
        let (mut text, mut places, mut end) = (String::new(), HashMap::new(), 0);
        file.read_to_string(&mut text)?;
        for line in text.split_inclusive('\n') {
            if let Some((key, value)) = line.trim_end().split_once('=') {
                places.insert(key.to_owned(), (end + key.len() as u64 + 1, value.len()));
            }
            end += line.len() as u64;
        }
        Ok(Diary { file, end, places })
    }

    fn put(&mut self, key: &str, value: &str) -> std::io::Result<()> {
        writeln!(self.file, "{key}={value}")?;
        self.places.insert(key.to_owned(), (self.end + key.len() as u64 + 1, value.len()));
        self.end += (key.len() + value.len() + 2) as u64;
        Ok(())
    }

    fn get(&self, key: &str) -> std::io::Result<Option<String>> {
        let Some(&(place, length)) = self.places.get(key) else {
            return Ok(None);
        };
        let mut value = vec![0; length];
        self.file.read_exact_at(&mut value, place)?;
        Ok(Some(String::from_utf8_lossy(&value).into_owned()))
    }
}

fn main() -> std::io::Result<()> {
    let mut diary = Diary::open("cellar.txt")?;
    diary.put("latte", "450")?;
    diary.put("tea", "280")?;
    diary.put("latte", "470")?;
    println!("latte: {:?}", diary.get("latte")?);
    drop(diary);

    let diary = Diary::open("cellar.txt")?; // like after a restart
    println!("after the restart: {:?}, milk: {:?}", diary.get("latte")?, diary.get("milk")?);
    print!("the file:\n{}", std::fs::read_to_string("cellar.txt")?);
    Ok(())
}
```

```bash
cargo run -q
```

```text
latte: Some("470")
after the restart: Some("470"), milk: None
the file:
latte=450
tea=280
latte=470
```

- **Writing** is appending. That is the quickest thing that a disk can do.
- **Reading** is one look into the map and one single access to the disk. `read_exact_at` reads from a certain place without moving a cursor.
- **The old value** (450) remains in the file. At some time, somebody has to clean up.

With a proper format, that is a real product: the database Riak used this idea under the name *Bitcask*. It has three weaknesses. All keys must fit into memory. There is no order, so no "all orders from today". And nothing in it notices a power cut.

### Three places

A larger cellar divides the work:

```scene
title Log, memory, tables
in phone 0,1.2 "put" "tea = 280"
log list 45,0 "Log" "only for emergencies"
mem chip 45,2.4 "Memory" "sorted, newest"
t1 file 98,0.6 "Table 2" "sorted, fixed"
t2 file 98,2.4 "Table 1" "older"
in -- log
in -- mem
mem -- t1
t1 .. t2
step First into the log, and out to the disk. From now on, it is safe. | in>log "append, sync" orange | log
step Then into memory, sorted by key. From now on, everybody can see it. | in>mem "insert" blue | mem
step When the memory is full, it is written into a file as a whole. It is sorted, and it is never changed again. The log can go. | mem>t1 "flush" green | t1
step When there are many tables, they become one. Old values disappear. | t2>t1 "merge" gray | t1,t2
step Reading goes from new to old: memory, table 2, table 1. The first answer counts. | t1>mem "" blue; t2>t1 "" blue | mem
```

This building is called **LSM tree** (*log-structured merge tree*). RocksDB, Cassandra, ScyllaDB, and the storage of many large clouds stand on it.

:::tip[First visit?]
Read the basics, "What Ok means" and "The list that is exchanged in one step". With this, you understand more about disks than most programmers. Take the code for tables and merging in the second round.
:::

## Why this matters

For about twenty years, PostgreSQL did this: write data, call `fsync`, and if that reports an error, simply try again later. In March 2018, the developer Craig Ringer brought a case to the mailing list in which data had disappeared in this way.

The reason: when Linux can't write a page to the disk, it reports the error with `fsync`. **Once.** Then it regarded the page as clean, and threw it away. The second `fsync` said "everything fine". It told the truth: there was nothing left to be written. PostgreSQL believed it, and deleted its log.

The affair has the name *fsyncgate*, and it concerned MySQL and MongoDB as well. Since February 2019, PostgreSQL has ended itself after a failed `fsync`, and reads everything anew from its log. We'll do the same: after an error while writing, the store refuses all further writes.

## Objectives

After this page you can:

- say exactly when data is safe, and measure what it costs
- build a log that notices half writes by itself
- write sorted tables with an index and a filter, and read one key with a single access
- merge many sorted sources with a constant amount of memory
- exchange several files in one step, so that every crash leaves a valid state behind
- test a crash without pulling a plug

## Prerequisites

- [Collections](/programming/rust/16-collections/) (`BTreeMap`, `partition_point`), [Iterators](/programming/rust/20-iterators/), [Lifetimes](/programming/rust/12-lifetimes/)
- [Linux from Rust](/programming/rust/47-linux/): `strace` and system calls
- [Testing](/programming/rust/24-testing/): tests with random data

## Mental model

There are **three** depths at which a byte can be, and three kinds of accident:

```boxes
title Who survives what?
row In the program (BufWriter, BTreeMap)
seg crash of the program: lost | power cut: lost | red | 10
row In the kernel (after write)
seg crash of the program: safe | the kernel goes on | green | 5
seg power cut: lost | up to 30 seconds | red | 5
row On the disk (after sync)
seg crash of the program: safe | | green | 5
seg power cut: safe | | green | 5
```

And the disk itself also lies sometimes: it can be damaged, or have written only half a block at the moment of the power cut. Therefore, everything gets a checksum.

## In depth

### What Ok means

`sync_data` is the system call `fdatasync`: "kernel, bring everything of this file to the disk, and come back only when it is there". `sync_all` (`fsync`) also takes along the information *about* the file, such as the date of change.

What does it cost? Our finished program has a command for measuring. Always 100 bytes per value; the second number is how many entries go into **one** `write` with **one** `sync`:

```bash norun
cellar one   measure   2000    1
cellar many  measure 100000  100
cellar more  measure 300000 1000
```

```text title="Example run"
     8064 entries per second, slowest write 2.8ms, 0 tables
   147038 entries per second, slowest write 19.2ms, 4 tables
   462147 entries per second, slowest write 150.1ms, 4 tables
```

(On a fast server disk. On a disk in a laptop, the first line can well be 200.)

The `sync` costs nearly the same, no matter how much there is to bring away. So the trick of all databases is: **collect**. If a hundred guests want to write at the same time, one `sync` is enough for all of them. This is called *group commit*, and we use it on the [next page](/programming/rust/54-database-server/).

And look at the slowest write: 150 ms. That is somebody who had bad luck, and had to wait for a merge. More about this under "In production".

### A frame that proves itself

What does the end of a log look like when the power has failed in the middle of writing? Perhaps half an entry. Perhaps the right length, but the contents are zeros. The reader must be able to recognise this without help. So each entry gets a frame:

```boxes
title A frame
row
seg CRC | 4 bytes, over all that follows | orange | 2
seg length | 4 bytes | blue | 1.6
seg contents | entries: key length, value length, key, value | green | 6
```

```bash
cd ..
cargo new --lib cellar -q
cd cellar
cargo add anyhow crc32fast -q
cargo add xxhash-rust --features xxh3 -q
```

```rust title="src/frame.rs"
//! A frame is a piece of a file that proves its own correctness:
//! checksum (4 bytes), length (4 bytes), contents.
use anyhow::{Context, ensure};

/// A key with its value. `None` means: deleted.
pub type Entry = (Vec<u8>, Option<Vec<u8>>);

const HEAD: usize = 8;
const DELETED: u32 = u32::MAX;

pub fn wrap(contents: &[u8]) -> Vec<u8> {
    let mut frame = Vec::with_capacity(HEAD + contents.len());
    let length = (contents.len() as u32).to_le_bytes();
    let mut sum = crc32fast::Hasher::new();
    sum.update(&length);
    sum.update(contents);
    frame.extend(sum.finalize().to_le_bytes());
    frame.extend(length);
    frame.extend(contents);
    frame
}

/// The contents of the first frame, and what comes after it. `None` if it is not complete or damaged.
pub fn unwrap(bytes: &[u8]) -> Option<(&[u8], &[u8])> {
    let (sum, rest) = bytes.split_first_chunk::<4>()?;
    let (length, after) = rest.split_first_chunk::<4>()?;
    let length = u32::from_le_bytes(*length) as usize;
    let contents = after.get(..length)?;
    (crc32fast::hash(&rest[..4 + length]) == u32::from_le_bytes(*sum))
        .then(|| (contents, &after[length..]))
}

pub fn put_entry(out: &mut Vec<u8>, key: &[u8], value: Option<&[u8]>) {
    out.extend((key.len() as u32).to_le_bytes());
    out.extend(value.map_or(DELETED, |v| v.len() as u32).to_le_bytes());
    out.extend(key);
    out.extend(value.unwrap_or_default());
}

pub fn entries(mut bytes: &[u8]) -> anyhow::Result<Vec<Entry>> {
    let mut list = vec![];
    while !bytes.is_empty() {
        let key_length = number(&mut bytes)? as usize;
        let value_length = number(&mut bytes)?;
        let key = take(&mut bytes, key_length)?.to_vec();
        let value = match value_length {
            DELETED => None,
            n => Some(take(&mut bytes, n as usize)?.to_vec()),
        };
        list.push((key, value));
    }
    Ok(list)
}

pub fn number(bytes: &mut &[u8]) -> anyhow::Result<u32> {
    Ok(u32::from_le_bytes(take(bytes, 4)?.try_into()?))
}

pub fn take<'a>(bytes: &mut &'a [u8], count: usize) -> anyhow::Result<&'a [u8]> {
    ensure!(
        count <= bytes.len(),
        "{count} bytes expected, {} there",
        bytes.len()
    );
    bytes.split_off(..count).context("just checked")
}
```

- **`crc32`** is a checksum that finds accidents: turned bits, half blocks. It doesn't protect against attackers, who can simply calculate it anew.
- **The length is checked too.** Otherwise, eight zeros would be a valid empty frame: length 0, and the CRC-32 of nothing is 0. Exactly such zeros stand at the end of files after a power cut on some file systems.
- **`DELETED`:** deleting is writing as well. "The key `tea` does not exist any more" is an entry, a **tombstone**. We'll see in a moment why it can't be left out.
- **`bytes.split_off(..count)`** on a `&mut &[u8]` cuts off the first piece and moves the rest forward. That is how you read formats in Rust without a single index.

### Sorted tables

The memory is a `BTreeMap`, so it is already sorted. If it is written out from front to back, a sorted file comes into being. In a sorted file, you need not remember every key, but only the first one of each **block**:

```boxes
title A table, read from the end
row File
seg block 0 | ant ... cake | green | 2
seg block 1 | coffee ... latte | green | 2
seg block 2 | milk ... tea | green | 2
seg filter | 10 bits per key | purple | 1.4
seg index | ant → 0, coffee → 1, milk → 2 | blue | 2.4
seg 8 | where the filter begins | orange | 2
```

Looking for `juice`: the last block that begins with something not larger is block 1 (`coffee`). Read only this one, 4 KB. Either it is in there, or nowhere.

But in a store with many tables, "nowhere" is the usual case: the key is in table 7, and we ask the six newer ones in vain. For this, there is the **Bloom filter**. It is a row of bits. Each key sets 7 of them, at places that follow from its hash. If only one of the 7 is not set when asking, the key is **certainly** not there. If all are set, it is *probably* there. With 10 bits per key, the filter is wrong in about 1 of 100 cases, and that costs only one access in vain.

```rust title="src/table.rs"
//! A sorted file that is written once and never changed again:
//! blocks of about 4 KB, then the index with the filter, then 8 bytes that say where the index begins.
use crate::frame::{self, Entry};
use anyhow::Context;
use std::fs::File;
use std::io::{BufWriter, Write};
use std::os::unix::fs::FileExt;
use std::path::Path;
use xxhash_rust::xxh3::xxh3_128;

const BLOCK: usize = 4096;
const BITS_PER_KEY: usize = 10;
const HASHES: u64 = 7;

/// Says "certainly not there" or "perhaps there".
struct Filter(Vec<u8>);

impl Filter {
    fn new(hashes: &[u128]) -> Self {
        let mut filter = Filter(vec![0; (hashes.len() * BITS_PER_KEY).div_ceil(8).max(8)]);
        for &hash in hashes {
            for bit in filter.bits(hash) {
                filter.0[bit / 8] |= 1 << (bit % 8);
            }
        }
        filter
    }

    /// Seven places out of two hashes: a, a+b, a+2b ...
    fn bits(&self, hash: u128) -> [usize; HASHES as usize] {
        let (a, b) = (hash as u64, (hash >> 64) as u64);
        let count = self.0.len() as u64 * 8;
        std::array::from_fn(|i| (a.wrapping_add(b.wrapping_mul(i as u64)) % count) as usize)
    }

    fn may_contain(&self, hash: u128) -> bool {
        self.bits(hash)
            .iter()
            .all(|bit| self.0[bit / 8] & (1 << (bit % 8)) != 0)
    }
}

pub struct Table {
    file: File,
    /// First key of each block, and where it is.
    index: Vec<(Vec<u8>, u64, usize)>,
    filter: Filter,
}

/// Writes sorted entries into a new file. When this returns, they are safely on the disk.
pub fn write(
    path: &Path,
    entries: impl Iterator<Item = anyhow::Result<Entry>>,
) -> anyhow::Result<Table> {
    let mut out = BufWriter::new(File::create(path)?);
    let (mut index, mut hashes, mut position) = (vec![], vec![], 0u64);
    let (mut block, mut first) = (vec![], None);
    let mut entries = entries.peekable();
    while let Some(entry) = entries.next() {
        let (key, value) = entry?;
        hashes.push(xxh3_128(&key));
        frame::put_entry(&mut block, &key, value.as_deref());
        first.get_or_insert(key);
        if block.len() >= BLOCK || entries.peek().is_none() {
            let bytes = frame::wrap(&block);
            out.write_all(&bytes)?;
            index.push((
                first.take().expect("the block has an entry"),
                position,
                bytes.len(),
            ));
            position += bytes.len() as u64;
            block.clear();
        }
    }
    let filter = Filter::new(&hashes);
    let mut tail = (filter.0.len() as u32).to_le_bytes().to_vec();
    tail.extend(&filter.0);
    for (key, position, length) in &index {
        tail.extend((key.len() as u32).to_le_bytes());
        tail.extend(key);
        tail.extend(position.to_le_bytes());
        tail.extend((*length as u32).to_le_bytes());
    }
    out.write_all(&frame::wrap(&tail))?;
    out.write_all(&position.to_le_bytes())?;
    out.into_inner()?.sync_all()?;
    Table::open(path)
}

impl Table {
    pub fn open(path: &Path) -> anyhow::Result<Self> {
        let file = File::open(path).with_context(|| format!("{} is missing", path.display()))?;
        let length = file.metadata()?.len();
        let end = length.checked_sub(8).context("the file is too short")?;
        let mut position = [0; 8];
        file.read_exact_at(&mut position, end)?;
        let position = u64::from_le_bytes(position);
        let mut bytes = vec![0; end.checked_sub(position).context("the end is damaged")? as usize];
        file.read_exact_at(&mut bytes, position)?;
        let (mut tail, _) = frame::unwrap(&bytes)
            .with_context(|| format!("{}: the index is damaged", path.display()))?;
        let tail = &mut tail;
        let filter_length = frame::number(tail)? as usize;
        let filter = Filter(frame::take(tail, filter_length)?.to_vec());
        let mut index = vec![];
        while !tail.is_empty() {
            let key_length = frame::number(tail)? as usize;
            let key = frame::take(tail, key_length)?.to_vec();
            let position = u64::from_le_bytes(frame::take(tail, 8)?.try_into()?);
            index.push((key, position, frame::number(tail)? as usize));
        }
        Ok(Table {
            file,
            index,
            filter,
        })
    }

    fn block(&self, number: usize) -> anyhow::Result<Vec<Entry>> {
        let (_, position, length) = self.index[number];
        let mut bytes = vec![0; length];
        self.file.read_exact_at(&mut bytes, position)?;
        let (contents, _) =
            frame::unwrap(&bytes).with_context(|| format!("block {number} is damaged"))?;
        frame::entries(contents)
    }

    /// `None`: this table knows nothing about the key. `Some(None)`: it knows that it is deleted.
    pub fn get(&self, key: &[u8]) -> anyhow::Result<Option<Option<Vec<u8>>>> {
        if !self.filter.may_contain(xxh3_128(key)) {
            return Ok(None);
        }
        // The last block whose first key is not larger.
        let Some(number) = self
            .index
            .partition_point(|(first, ..)| first.as_slice() <= key)
            .checked_sub(1)
        else {
            return Ok(None);
        };
        let mut entries = self.block(number)?;
        Ok(entries
            .binary_search_by(|(k, _)| k.as_slice().cmp(key))
            .ok()
            .map(|i| entries.swap_remove(i).1))
    }

    /// All entries from this key on, in order. Never more than one block in memory.
    pub fn from<'a>(&'a self, key: &'a [u8]) -> impl Iterator<Item = anyhow::Result<Entry>> + 'a {
        let start = self
            .index
            .partition_point(|(first, ..)| first.as_slice() <= key)
            .saturating_sub(1);
        (start..self.index.len())
            .flat_map(|number| match self.block(number) {
                Ok(entries) => entries.into_iter().map(Ok).collect(),
                Err(error) => vec![Err(error)],
            })
            .filter(move |entry| entry.as_ref().map_or(true, |(k, _)| k.as_slice() >= key))
    }
}
```

Three decisions that one sees only at the second glance:

1. **Why not `DefaultHasher`?** Its result may change with every Rust version. In memory, that's no problem. In a file that is still to be read in ten years, it would be a catastrophe: the filter would say "certainly not there" for everything. What goes to disk needs a hash with a **fixed definition**, here XXH3.
2. **`write` takes an iterator**, not a list. So the same function also writes the merge of two giant tables, with only one block in memory.
3. **A damaged block is an error.** Not `None`! "I don't know" and "that doesn't exist" are two completely different answers.

### Merging

Without cleaning up, there would be more and more tables, and each read would become slower. So: many sorted ones become one sorted one. You know this from card games. Each player has a sorted pile. Who has the smallest card on top? Lay it down, go on.

```scene
title Merging: the newest wins
a list 0,0 "New" "latte 470, tea -"
b list 0,2 "Old" "latte 450, milk 90, tea 280"
m gear 50,1 "Merge" "smallest key first"
o file 98,1 "One table" "latte 470, milk 90"
a -- m
b -- m
m -- o
step Both have "latte" on top. The newer one counts, the older one is skipped. | a>m "latte 470" green; b>m "latte 450" red | a,b
step Now "tea" and "milk" are on top. Milk is smaller. | b>m>o "milk 90" green | b
step "tea" is a tombstone in the new one. The old value is skipped. | a>m "tea deleted" orange; b>m "tea 280" red | m
step And the tombstone itself? If there is nothing older any more, it can go as well. | m>o "nothing" gray | o
```

The last step has a trap. A tombstone may only be thrown away if **no older table** exists in which the key could still stand. Otherwise, the old value rises from the grave: deleted things come back. As we always merge *all* tables, it is allowed here. During a `flush` it is not.

### The list that is exchanged in one step

A flush does several things: write a table, begin a new log, delete the old log. What if the power fails between two of them? You could think through each case. Or make sure that there is only **one single moment** that counts:

```mermaid
flowchart TD
  A["1. Write 7.table, sync"] --> B["2. Create 8.log, empty"]
  B --> C["3. Write list.new: 8, 7, 5, 3<br/>sync the file, sync the folder"]
  C --> D["4. rename list.new to list<br/><b>this is the moment</b>"]
  D --> E["5. Sync the folder"]
  E --> F["6. Delete old files"]
```

`rename` within a file system is **atomic**: whoever opens `list` gets the old one or the new one, never half of one. Before step 4, the old list applies, and the new files are rubbish that the next start clears away. After it, the new list applies. There is no in between.

Even the folder needs a `sync`: the *name* of a file is part of the contents of the folder, not of the file. This step is forgotten most often of all.

Now everything together:

```rust title="src/lib.rs"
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
```

Look at these places in peace:

- **`write`** sets `broken = true` first, and only at the very end back to `false`. Each `?` in between leaves the store locked. That's the lesson from fsyncgate, in two lines.
- **`replay`** cuts off the damaged end. If it stayed, the new entries would be appended *behind* it, and the next start would stop reading before them.
- **`Merge`** can only look at the top card of each pile. For this there is `Peekable`, with `peek` and `next_if`.
- **`from`** gives an iterator that borrows the store. So nobody can write while somebody is reading. The compiler sees to it. (Real databases want exactly this at the same time, and keep several versions of an entry for it: MVCC.)
- **`lock.try_lock()`**: two processes with the same store would destroy it. The lock belongs to the open file, so it also disappears when the program crashes.

## Worked example

A small command line, to be able to touch it:

```rust title="src/main.rs"
use anyhow::{Context, bail};
use cellar::{Options, Store};
use std::time::Instant;

fn main() -> anyhow::Result<()> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let words: Vec<&str> = arguments.iter().map(String::as_str).collect();
    let mut store = Store::open(
        words.first().context("usage: cellar FOLDER COMMAND ...")?,
        Options::default(),
    )?;
    match words[1..] {
        ["put", key, value] => store.put(key.as_bytes(), value.as_bytes())?,
        ["get", key] => match store.get(key.as_bytes())? {
            Some(value) => println!("{}", String::from_utf8_lossy(&value)),
            None => bail!("{key} is not there"),
        },
        ["del", key] => store.delete(key.as_bytes())?,
        ["list", from] => {
            for entry in store.from(from.as_bytes()) {
                let (key, value) = entry?;
                println!(
                    "{} = {}",
                    String::from_utf8_lossy(&key),
                    String::from_utf8_lossy(&value)
                );
            }
        }
        // Writes order 1, order 2 ... for ever, and says each number only when it is safe.
        ["rush"] => {
            for number in 1u64.. {
                store.put(format!("order/{number:08}").as_bytes(), b"a coffee")?;
                println!("{number}");
            }
        }
        ["count"] => println!("{}", store.from(b"").count()),
        // How long do so many writes take, with so many entries each?
        ["measure", entries, together] => {
            let (entries, together): (usize, usize) = (entries.parse()?, together.parse()?);
            let keys: Vec<String> = (0..entries)
                .map(|i| format!("guest/{:08}", i * 7919 % entries))
                .collect();
            let start = Instant::now();
            let mut slowest = start.elapsed();
            for some in keys.chunks(together) {
                let one = Instant::now();
                let changes: Vec<_> = some
                    .iter()
                    .map(|key| (key.as_bytes(), Some(&[b'x'; 100][..])))
                    .collect();
                store.write(&changes)?;
                slowest = slowest.max(one.elapsed());
            }
            let per_second = entries as f64 / start.elapsed().as_secs_f64();
            println!(
                "{per_second:>9.0} entries per second, slowest write {slowest:.1?}, {} tables",
                store.files()
            );
        }
        _ => bail!(
            "commands: put KEY VALUE, get KEY, del KEY, list FROM, rush, count, measure ENTRIES TOGETHER"
        ),
    }
    Ok(())
}
```

```bash
cargo build -q --release
alias cellar=target/release/cellar; shopt -s expand_aliases
cellar shop put latte 450
cellar shop put tea 280
cellar shop put latte 470
cellar shop del tea
cellar shop list ""
ls shop
od -A d -t x1z shop/1.log
```

```text
latte = 470
1.log
list
lock
0000000 54 7c c2 7f 10 00 00 00 05 00 00 00 03 00 00 00  >T|..............<
0000016 6c 61 74 74 65 34 35 30 39 d9 32 bd 0e 00 00 00  >latte4509.2.....<
0000032 03 00 00 00 03 00 00 00 74 65 61 32 38 30 d6 1e  >........tea280..<
0000048 f4 4d 10 00 00 00 05 00 00 00 03 00 00 00 6c 61  >.M............la<
0000064 74 74 65 34 37 30 39 ed 91 83 0b 00 00 00 03 00  >tte4709.........<
0000080 00 00 ff ff ff ff 74 65 61                       >......tea<
0000089
```

Four starts of the program, and everything is still there. `od` shows the bytes of the log (`-A d`: count the bytes in decimal on the left; `-t x1z`: show them as hexadecimal numbers, with the letters on the right). You can read it: 4 bytes checksum, `10` = 16 bytes length (hexadecimal), key length 5, value length 3, `latte450`. And at the bottom, the tombstone: `ff ff ff ff` instead of a length, then `tea` without a value.

And what does the kernel see?

```bash
strace -e trace=write,fdatasync,fsync,rename target/release/cellar shop put milk 90
```

```text title="Example run"
write(4, "6Z\10^\16\0\0\0\4\0\0\0\2\0\0\0milk90", 22) = 22
fdatasync(4)                            = 0
+++ exited with 0 +++
```

First `write`, then `fdatasync`, and only after that `Ok`. If this second line is missing in your own program, it is lying.

**Now shoot.** `rush` writes orders without end, and prints the number of each one, but only when `put` has said `Ok`. After one second, it is killed with `kill -9`, in the middle of its work, ten times in a row:

```bash
for round in $(seq 10); do
  rm -rf rush
  target/release/cellar rush rush > said.txt & 
  sleep 0.5
  kill -9 $!; wait $! 2> /dev/null
  echo "said: $(tail -1 said.txt)   in the store: $(target/release/cellar rush count)"
done
```

```text title="Example run"
said: 2520   in the store: 2521
said: 3983   in the store: 3984
said: 4483   in the store: 4484
said: 2982   in the store: 2983
said: 5219   in the store: 5220
said: 4589   in the store: 4590
said: 5009   in the store: 5010
said: 3952   in the store: 3953
said: 5159   in the store: 5160
said: 6505   in the store: 6506
```

"In the store" may be **larger** by one than "said": the write was safe, but there was no time left to say so. It must never be smaller. This is exactly the "perhaps it was done all the same" from [gRPC and message queues](/programming/rust/41-grpc-and-queues/).

`kill -9` proves only the first kind of accident, the crash of the program. The kernel has survived, and with it everything that was only "written". For the power cut, there are the tests in the lab: they cut off the log after **every single byte**, and check that whole writes come out each time. Databases go further, with simulated disks that throw away everything that has not been synced. You will see such a thing on the page [Large systems](/programming/rust/58-large-systems/).

**What you should remember:** Safe means: written, synced, and the name synced too. Append instead of changing. Let every piece prove itself with a checksum. Lead everything up to one single atomic moment. And if writing has failed, trust nothing any more.

## Demo lab

Three places are empty: `frame::unwrap`, the loop in `replay`, and `Merge::next`. The tests are complete, also the one with the cut at each byte.

```bash norun
./53-storage-engine/setup.sh
cd ~/rust-labs/53-storage-engine
cargo test
```

Begin with `unwrap`, then `a_torn_log_gives_whole_writes_only`. The large test `like_a_map_but_after_a_restart_too` compares 30,000 random steps with a `BTreeMap`. If it passes, you have done nearly everything right.

## Exercises

### Recall

1. What survives a crash of the program, but not a power cut?
2. What does a Bloom filter say when it is wrong?
3. Why is the folder synced?

<details>
<summary>Solutions</summary>

1. Everything that has been handed over with `write`, but not brought to the disk with `sync`.
2. "Perhaps there", although the key is missing. The other way round never happens.
3. Because names belong to the contents of the folder. Without it, the file could be on the disk, but without a name.

</details>

### Apply

1. Add a command `cellar FOLDER incr KEY`, which raises a number by 1. What happens with a crash between reading and writing?
2. Count how often the filter was wrong: "perhaps" said, but not found.
3. Write `prefix(&self, p)`: all entries whose key begins with `p`.

<details>
<summary>Solutions</summary>

1. `let n: u64 = store.get(k)?.map_or(Ok(0), |v| std::str::from_utf8(&v)?.parse())...; store.put(k, (n + 1).to_string().as_bytes())`. With a crash in between, nothing has happened, the old number applies. It would only be dangerous if two did it at the same time, but `&mut self` and the lock on the file prevent that.
2. Two `AtomicU64` in `Table` (atomics, because `get` has only `&self`). Raise one when the filter says "perhaps", the other when the `binary_search` finds nothing. Expected: a bit less than 1 %.
3. `self.from(p).take_while(|e| e.as_ref().map_or(true, |(k, _)| k.starts_with(p)))`. Because of the order, all keys with the same beginning stand together. `map_or(true, ..)` lets errors through.

</details>

### Troubleshoot

1. After a power cut, a store reports "the list is damaged", because the file `list` is empty. The author had written it with `fs::write` and renamed it. What was missing?
2. A colleague calls `sync_data` in `Drop` of the store, "so that everything is safe in the end". What do you think of it?
3. The store has 5 GB, but `list ""` shows 100 MB of values.

<details>
<summary>Solutions</summary>

1. The `sync_all` **before** the rename. The new name had reached the disk, the contents had not. Some file systems (ext4) try to save such programs, but you can't rely on it.
2. `Drop` does not run with a power cut, nor with `kill -9`. And it can't return an error. Too late and too quiet.
3. Old values and tombstones that have not been merged yet. With us, it can happen only between two merges. With 5 GB, look at whether merging fails every time (disk full?). By the way: merging needs space for the old **and** the new file for a short time.

</details>

### Design

1. The merge blocks everybody for 150 ms. How could it run in the background?
2. One merge always rewrites everything. At 1 TB, that would be terrible. What do the large ones do?
3. When would you take a B-tree instead of an LSM tree?

<details>
<summary>Solutions</summary>

1. Tables never change, so a thread can read them without a lock: `Arc<Table>`. It writes the new file, then takes the lock only for exchanging the list. Attention: meanwhile, new tables may have been added. They must stay, and tombstones may be dropped only if the *oldest* table was part of it. And if it can't keep up, writers must be slowed down.
2. Levels: level 1 has 10 files, level 2 has 100, each level ten times as many. Within a level, no two files overlap. A merge takes one file, and the few overlapping ones of the next level. This is called *leveled compaction*.
3. With many reads and few writes, and with long transactions. A B-tree has each key in exactly one place, so it reads evenly fast. An LSM tree writes faster and is more compact, but reads in several places.

</details>

## Break-fix scenario

Time limit: 30 minutes. `./53-storage-engine/break.sh`, then `~/rust-labs/53-storage-engine-broken`.

**The message:** "Two ghosts in the cellar. Drinks that we deleted from the menu are back after some days. And after the second power cut of the week, orders were missing. After the first one, everything had been fine!"

<details>
<summary>Solution</summary>

1. `cargo test` lets `like_a_map_but_after_a_restart_too` fail: `get` finds something that the map does not have any more. In `flush`, the tombstones are filtered out "to save space". But in the older tables the value still stands, and nobody covers it any longer. Repair: write *all* entries during a flush. Tombstones may go only in `merge`, where nothing older remains.
2. `a_torn_log_gives_whole_writes_only` fails at the part "it must be possible to go on". `replay` stops at the torn place, correctly, but it leaves the rubbish standing. New orders are appended behind it. They are in memory, so everything looks good. At the *next* start, reading stops at the old rubbish, and everything after it is lost. Repair: `set_len` to the last good byte, and `sync_all`.
3. Lesson: test not only the crash, but also life **after** the crash, and the second one.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which method of File brings the data to the disk, without the information about the file?
= sync_data | sync_data() | file.sync_data()
! It is the system call fdatasync.

? The program is ended with kill -9 after write_all, without sync. Are the bytes lost?
- Yes
+ No, the kernel has them and writes them out later
- Only the last 4 KB
! Only a power cut or a crash of the kernel would lose them.

? What is a tombstone?
- A damaged block
+ An entry that says: this key is deleted
- The end of the log
! It covers older values in other tables.

? When may a tombstone be thrown away?
- After 30 seconds
- With each flush
+ When merging, if no older table is left that could contain the key
! Otherwise, deleted things come back.

? A Bloom filter says "not there". Is that certain?
+ Yes
- No, in 1 % of cases it is wrong
- Only with small tables
! It is wrong only with "perhaps there".

? Which operation makes the new list valid in one single step?
= rename | fs::rename | mv
! Whoever opens the file sees either the old one or the new one.

? What is the right reaction to a failed fsync?
- Try it again until it works
+ Stop writing, and recover from the log
- Ignore it, the kernel writes later
! The kernel may already have thrown away the pages.

? Why must the damaged end of the log be cut off?
- To save space
+ Because new entries behind it would never be read
- Because the checksum would otherwise be wrong
! The next start stops at the damaged place.

? Why not use DefaultHasher for the filter in the file?
- It is too slow
+ Its results may change with a new Rust version
- It can hash only text
! What goes to disk needs a fixed definition.

? What is it called when one sync is used for the writes of many callers?
= group commit | Group commit | group-commit
! The most important trick for fast and still safe databases.
```

## Common mistakes

- Taking `flush()` for `sync`. `flush` only empties the buffer of your program into the kernel.
- Writing over a file instead of writing a new one and renaming it.
- Forgetting the sync of the folder.
- `BufWriter` dropped without checking: errors while writing the last piece disappear. `into_inner()?` shows them.
- Answering "not found" when a block is damaged.
- Reading a length from a file and allocating so much memory, before the checksum has been checked. (We do `get(..length)` on what is really there.)

## In production

You will hardly ever write a store of your own. But you will **choose** one, and now you know the questions:

| Store | Kind | Remark |
| --- | --- | --- |
| SQLite (`rusqlite`, `sqlx`) | B-tree, SQL | The right choice for most programs on one computer |
| RocksDB (`rocksdb`) | LSM, C++ | The workhorse. Hundreds of settings |
| `redb` | B-tree, pure Rust | Small, safe, stable format |
| `fjall` | LSM, pure Rust | Built like ours, only grown-up |

Ask of each one: is it synced at every commit by default? (Many say "after one second".) What happens to the slowest writes during a merge? And have you ever tried to restore the backup?

Files are deleted by a merge while a backup copies them: so make a backup through the database, not with `cp`.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | `file.Sync()`, and errors that one may forget to check. Good neighbours: Pebble, bbolt. See [the Go storage engine](/programming/go/41-storage-engine/) |
| Python | `file.flush()` **and** `os.fsync(file.fileno())`, both are needed. Usually `sqlite3` from the standard library: [Databases](/programming/python/27-databases/) |
| Theory | Bloom filters, B-trees and LSM trees in the course on algorithms: [Structures in systems](/programming/dsa/43-structures-in-systems/) |

## Oral questions

1. Explain to Lena what `Ok` after `write_all` promises, and what not. (See [What Ok means](#what-ok-means))
2. How does the reader recognise a half-written entry? ([A frame that proves itself](#a-frame-that-proves-itself))
3. What way does a `get` take, and where does the filter save work? ([Sorted tables](#sorted-tables))
4. Why do deleted things need an entry? ([Merging](#merging))
5. How do you exchange several files in one step? ([The list that is exchanged in one step](#the-list-that-is-exchanged-in-one-step))

## Cheat sheet

| Goal | Way |
| --- | --- |
| Bring to the disk | `file.sync_data()?`, for new files `sync_all()?` |
| Make a name safe | `File::open(folder)?.sync_all()?` |
| Exchange a file | write new, sync, `rename`, sync the folder |
| Read at one place | `FileExt::read_exact_at(&mut buffer, position)` |
| Cut off a file | `file.set_len(n)?` |
| Block of a key | `index.partition_point(|b| b.first <= key).checked_sub(1)` |
| Checksum | `crc32fast::hash(bytes)` |
| Only one process | `file.try_lock()?` |

## Primary sources

- [PostgreSQL wiki: Fsync Errors](https://wiki.postgresql.org/wiki/Fsync_Errors) and [the whole discussion](https://danluu.com/fsyncgate/)
- [Pillai and others: All File Systems Are Not Created Equal](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai): what programs wrongly believe about disks
- [O'Neil and others: The Log-Structured Merge-Tree](https://www.cs.umb.edu/~poneil/lsmtree.pdf)
- [Bitcask, the original text](https://riak.com/assets/bitcask-intro.pdf)
- `man 2 fsync`, `man 2 rename`, `man 2 open`

```next
win You know what "saved" really means, down to the last byte. You have a store that you can shoot at, and it only shrugs its shoulders.
hook "Wonderful", says Lena. "And now all forty cafés should use it." She thinks for a moment. "But it is a library. It lives inside **one** program." "Then we put a counter in front of it", says Ada. "And a language in which one orders. And a hundred thousand orders per second." "Per second?!" "If you do not wait for each answer."
/programming/rust/54-database-server/ | A database server
```
