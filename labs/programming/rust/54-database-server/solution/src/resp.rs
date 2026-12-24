//! The language of Redis (RESP 2). A request is a list of texts:
//! *2 CRLF $3 CRLF GET CRLF $3 CRLF tea CRLF
use bytes::{Buf, Bytes, BytesMut};

pub type Request = Vec<Bytes>;

/// All texts together.
pub const LONGEST: usize = 1 << 20;
const MOST_TEXTS: usize = 1000;

#[derive(Debug, PartialEq)]
pub struct Nonsense(pub &'static str);

/// Takes one request out of the buffer. `None`: not everything has arrived yet.
pub fn take(buffer: &mut BytesMut) -> Result<Option<Request>, Nonsense> {
    let Some((ends, length)) = measure(buffer)? else {
        return Ok(None);
    };
    let whole = buffer.split_to(length).freeze();
    Ok(Some(
        ends.into_iter()
            .map(|(start, end)| whole.slice(start..end))
            .collect(),
    ))
}

/// Where each text begins and ends, and how long the whole request is. Copies nothing.
#[allow(clippy::type_complexity)]
fn measure(buffer: &[u8]) -> Result<Option<(Vec<(usize, usize)>, usize)>, Nonsense> {
    let mut rest = buffer;
    let Some(count) = number(&mut rest, b'*')? else {
        return Ok(None);
    };
    if count == 0 || count > MOST_TEXTS {
        return Err(Nonsense("invalid number of texts"));
    }
    let mut places = vec![];
    for _ in 0..count {
        let Some(length) = number(&mut rest, b'$')? else {
            return Ok(None);
        };
        let start = buffer.len() - rest.len();
        if start.saturating_add(length) > LONGEST {
            return Err(Nonsense("request too long"));
        }
        if rest.len() < length + 2 {
            return Ok(None);
        }
        if &rest[length..length + 2] != b"\r\n" {
            return Err(Nonsense("the length does not fit the text"));
        }
        places.push((start, start + length));
        rest.advance(length + 2);
    }
    Ok(Some((places, buffer.len() - rest.len())))
}

/// A sign, a number, CRLF.
fn number(rest: &mut &[u8], sign: u8) -> Result<Option<usize>, Nonsense> {
    let Some(&first) = rest.first() else {
        return Ok(None);
    };
    if first != sign {
        return Err(Nonsense("unexpected sign"));
    }
    // A number needs few digits. Whoever sends more does not mean one.
    let line = &rest[1..rest.len().min(12)];
    let Some(end) = line.windows(2).position(|two| two == b"\r\n") else {
        return if line.len() == 11 {
            Err(Nonsense("number too long"))
        } else {
            Ok(None)
        };
    };
    let digits = str::from_utf8(&line[..end]).map_err(|_| Nonsense("not a number"))?;
    let number = digits.parse().map_err(|_| Nonsense("not a number"))?;
    rest.advance(1 + end + 2);
    Ok(Some(number))
}

pub fn write_request(out: &mut Vec<u8>, texts: &[&[u8]]) {
    out.extend(format!("*{}\r\n", texts.len()).bytes());
    texts.iter().for_each(|text| write_text(out, Some(text)));
}

pub fn write_text(out: &mut Vec<u8>, text: Option<&[u8]>) {
    match text {
        None => out.extend(b"$-1\r\n"),
        Some(text) => {
            out.extend(format!("${}\r\n", text.len()).bytes());
            out.extend(text);
            out.extend(b"\r\n");
        }
    }
}

pub fn write_number(out: &mut Vec<u8>, number: i64) {
    out.extend(format!(":{number}\r\n").bytes());
}

pub fn write_ok(out: &mut Vec<u8>, word: &str) {
    out.extend(format!("+{word}\r\n").bytes());
}

pub fn write_error(out: &mut Vec<u8>, text: &str) {
    out.extend(format!("-ERR {text}\r\n").bytes());
}

#[cfg(test)]
mod tests {
    use super::*;
    use rand::{RngExt, SeedableRng, rngs::StdRng};

    #[test]
    fn however_it_is_cut_the_result_is_the_same() {
        let mut bytes = vec![];
        write_request(&mut bytes, &[b"SET", b"tea", b"2\r\n80"]);
        write_request(&mut bytes, &[b"GET", b""]);
        for cut in 0..=bytes.len() {
            let (mut buffer, mut seen) = (BytesMut::new(), vec![]);
            for part in [&bytes[..cut], &bytes[cut..]] {
                buffer.extend_from_slice(part);
                while let Some(request) = take(&mut buffer).unwrap() {
                    seen.push(request);
                }
            }
            assert_eq!(
                seen,
                [vec!["SET", "tea", "2\r\n80"], vec!["GET", ""]],
                "cut after {cut}"
            );
        }
    }

    #[test]
    fn nonsense_is_refused_early() {
        for bytes in [
            "hello",
            "*-1\r\n",
            "*0\r\n",
            "*99999999999999",
            "*1\r\n$999999999\r\n",
            "*1\r\n$1\r\nabc",
            "*1\r\n:1\r\n",
        ] {
            assert!(take(&mut bytes.as_bytes().into()).is_err(), "{bytes:?}");
        }
    }

    #[test]
    fn random_bytes_never_panic() {
        let mut rng = StdRng::seed_from_u64(1);
        for _ in 0..200_000 {
            let length = rng.random_range(0..20);
            let bytes: Vec<u8> = (0..length)
                .map(|_| b"*$\r\n0123a-"[rng.random_range(0..10)])
                .collect();
            let _ = take(&mut bytes.as_slice().into());
        }
    }
}
