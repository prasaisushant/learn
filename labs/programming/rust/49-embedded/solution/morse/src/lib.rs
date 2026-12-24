//! Morse code as light: on for so long, then off for so long.
#![no_std]
#![forbid(unsafe_code)]

/// Times in units. A dot is one unit long, a dash three.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Flash {
    pub on: u8,
    /// 1 inside a letter, 3 after a letter, 7 after a word and at the end.
    pub off: u8,
}

/// All flashes for a text. Characters without a code are left out.
pub fn flashes(text: &str) -> impl Iterator<Item = Flash> {
    let letters = text.char_indices().filter_map(|(place, letter)| {
        let rest = &text[place + letter.len_utf8()..];
        Some((code(letter)?, rest))
    });
    letters.flat_map(|(code, rest)| {
        let end = if rest.is_empty() || rest.starts_with(' ') {
            7
        } else {
            3
        };
        code.bytes().enumerate().map(move |(n, sign)| Flash {
            on: if sign == b'-' { 3 } else { 1 },
            off: if n + 1 == code.len() { end } else { 1 },
        })
    })
}

/// Dots and dashes of a letter or a digit.
pub fn code(letter: char) -> Option<&'static str> {
    const LETTERS: [&str; 26] = [
        ".-", "-...", "-.-.", "-..", ".", "..-.", "--.", "....", "..", ".---", "-.-", ".-..", "--",
        "-.", "---", ".--.", "--.-", ".-.", "...", "-", "..-", "...-", ".--", "-..-", "-.--",
        "--..",
    ];
    const DIGITS: [&str; 10] = [
        "-----", ".----", "..---", "...--", "....-", ".....", "-....", "--...", "---..", "----.",
    ];
    match letter.to_ascii_uppercase() {
        letter @ 'A'..='Z' => Some(LETTERS[usize::from(letter as u8 - b'A')]),
        digit @ '0'..='9' => Some(DIGITS[usize::from(digit as u8 - b'0')]),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;
    use std::string::String;

    /// `#` for each unit of light, `.` for each unit of darkness.
    fn draw(text: &str) -> String {
        flashes(text)
            .map(|f| "#".repeat(f.on.into()) + &".".repeat(f.off.into()))
            .collect()
    }

    #[test]
    fn one_letter() {
        assert_eq!(draw("a"), "#.###.......");
        assert_eq!(draw("E"), "#.......");
    }

    #[test]
    fn gaps_between_letters_and_words() {
        assert_eq!(draw("ee"), "#...#.......");
        assert_eq!(draw("e e"), "#.......#.......");
    }

    #[test]
    fn unknown_characters_are_left_out() {
        assert_eq!(draw("e?e"), "#...#.......");
        assert_eq!(draw("¿ß"), "");
        assert_eq!(draw(""), "");
    }

    #[test]
    fn digits() {
        assert_eq!(draw("2"), "#.#.###.###.###.......");
    }
}
