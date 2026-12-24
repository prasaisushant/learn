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
