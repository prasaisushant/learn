use bytes::{Buf, Bytes, BytesMut};

pub const MAX: usize = 1024;

#[derive(Debug, PartialEq)]
pub struct TooLarge(pub usize);

/// A frame: 4 bytes with the length (big endian), then the content.
/// `Ok(None)`: not complete yet, `input` stays as it is.
/// More than `MAX` bytes of content are refused, before memory is reserved for them.
pub fn frame(input: &mut BytesMut) -> Result<Option<Bytes>, TooLarge> {
    let Some(head) = input.first_chunk::<4>() else { return Ok(None) };
    let length = u32::from_be_bytes(*head) as usize;
    if length > MAX {
        return Err(TooLarge(length));
    }
    if input.len() < 4 + length {
        input.reserve(4 + length - input.len());
        return Ok(None);
    }
    input.advance(4);
    Ok(Some(input.split_to(length).freeze()))
}
