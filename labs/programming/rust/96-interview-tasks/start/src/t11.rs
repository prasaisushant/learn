use bytes::{Bytes, BytesMut};

pub const MAX: usize = 1024;

#[derive(Debug, PartialEq)]
pub struct TooLarge(pub usize);

/// A frame: 4 bytes with the length (big endian), then the content.
/// `Ok(None)`: not complete yet, `input` stays as it is.
/// More than `MAX` bytes of content are refused, before memory is reserved for them.
pub fn frame(input: &mut BytesMut) -> Result<Option<Bytes>, TooLarge> {
    todo!()
}
