/// One entry of the log: length (4 bytes), checksum (4 bytes), content. All little endian.
pub fn entry(content: &[u8]) -> Vec<u8> {
    let sum = crc32fast::hash(content);
    todo!()
}

/// Reads a log after a power cut. Gives all whole entries from the front,
/// and the position up to which the file is good. Everything behind it gets cut off.
pub fn recover(log: &[u8]) -> (Vec<&[u8]>, usize) {
    todo!()
}
