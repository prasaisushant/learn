use bytes::BytesMut;
use tasks::t11::{MAX, TooLarge, frame};

fn write(content: &[u8]) -> Vec<u8> {
    [&(content.len() as u32).to_be_bytes()[..], content].concat()
}

#[test]
fn cut_into_any_pieces() {
    let text = [write(b"latte"), write(b""), write(b"2 x tea")].concat();
    for piece in 1..=text.len() {
        let (mut input, mut frames) = (BytesMut::new(), Vec::new());
        for part in text.chunks(piece) {
            input.extend_from_slice(part);
            while let Some(content) = frame(&mut input).unwrap() {
                frames.push(content);
            }
        }
        assert_eq!(frames, [&b"latte"[..], b"", b"2 x tea"], "pieces of {piece}");
        assert!(input.is_empty());
    }
}

#[test]
fn an_incomplete_one_stays() {
    let mut input = BytesMut::from(&write(b"latte")[..7]);
    assert_eq!(frame(&mut input), Ok(None));
    assert_eq!(input.len(), 7);
}

#[test]
fn a_stranger_says_four_gigabytes() {
    let mut input = BytesMut::from(&[255u8; 4][..]);
    assert_eq!(frame(&mut input), Err(TooLarge(u32::MAX as usize)));
    assert!(input.capacity() < 2 * MAX);
    let mut largest = BytesMut::from(&write(&[7; MAX])[..]);
    assert_eq!(frame(&mut largest).unwrap().unwrap().len(), MAX);
}
