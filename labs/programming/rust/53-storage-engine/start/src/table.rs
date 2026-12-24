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
