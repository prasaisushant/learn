//! Reads one line of the log, without copying anything out of it.

/// One request. All texts point into the line.
#[derive(Debug, PartialEq, Clone, Copy)]
pub struct Entry<'a> {
    pub address: &'a str,
    /// 0 to 23.
    pub hour: u8,
    pub method: &'a str,
    pub path: &'a str,
    pub status: u16,
    /// How long the answer took, in microseconds.
    pub micros: u64,
}

impl<'a> Entry<'a> {
    /// Gives `None` if the line does not have the known form.
    pub fn parse(line: &'a str) -> Option<Self> {
        todo!("step 2: read {line:?}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    const LINE: &str =
        r#"192.0.2.17 - - [24/Dec/2014:07:14:09 +0000] "GET /menu?lang=de HTTP/1.1" 200 512 0.012"#;

    #[test]
    fn a_normal_line() {
        let expected = Entry {
            address: "192.0.2.17",
            hour: 7,
            method: "GET",
            path: "/menu",
            status: 200,
            micros: 12_000,
        };
        assert_eq!(Entry::parse(LINE), Some(expected));
    }

    #[test]
    fn broken_lines() {
        for end in 0..LINE.len() - 5 {
            assert_eq!(Entry::parse(&LINE[..end]), None, "the first {end} bytes");
        }
        for (from, to) in [
            ("07:14", "24:14"),
            ("200", "abc"),
            ("0.012", "NaN"),
            ("0.012", "-1"),
        ] {
            assert_eq!(Entry::parse(&LINE.replace(from, to)), None, "{to}");
        }
    }

    proptest! {
        #[test]
        fn never_panics(line in ".*") {
            let _ = Entry::parse(&line);
        }
    }
}
