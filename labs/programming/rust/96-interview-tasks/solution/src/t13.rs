/// One entry of the log: length (4 bytes), checksum (4 bytes), content. All little endian.
pub fn entry(content: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(8 + content.len());
    out.extend_from_slice(&(content.len() as u32).to_le_bytes());
    out.extend_from_slice(&crc32fast::hash(content).to_le_bytes());
    out.extend_from_slice(content);
    out
}

/// Reads a log after a power cut. Gives all whole entries from the front,
/// and the position up to which the file is good. Everything behind it gets cut off.
pub fn recover(log: &[u8]) -> (Vec<&[u8]>, usize) {
    let mut entries = Vec::new();
    let mut rest = log;
    while let Some((content, behind)) = one(rest) {
        entries.push(content);
        rest = behind;
    }
    (entries, log.len() - rest.len())
}

fn one(log: &[u8]) -> Option<(&[u8], &[u8])> {
    let (length, log) = log.split_first_chunk::<4>()?;
    let (sum, log) = log.split_first_chunk::<4>()?;
    let (content, rest) = log.split_at_checked(u32::from_le_bytes(*length) as usize)?;
    // Eight zeros would be a valid empty entry. A file often ends with zeros after a power cut.
    let good = !content.is_empty() && crc32fast::hash(content) == u32::from_le_bytes(*sum);
    good.then_some((content, rest))
}
