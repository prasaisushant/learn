//! The best customers out of a large log.

pub mod quick;
pub mod slow;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Top {
    pub name: String,
    pub cents: u64,
}

/// Makes a log with random-looking lines `DATE;NAME;CENTS`. The same seed gives the same log.
pub fn make_log(lines: usize, customers: u64, mut seed: u64) -> String {
    let mut text = String::with_capacity(lines * 32);
    for n in 0..lines {
        seed ^= seed << 13;
        seed ^= seed >> 7;
        seed ^= seed << 17;
        let customer = seed % customers;
        match seed >> 40 & 1023 {
            0 => text.push_str("a damaged line\n"),
            1 => text.push_str("2026-12-24;Zoë;many\n"),
            _ => {
                let (day, cents) = (n % 28 + 1, 200 + (seed >> 20) % 700);
                text.push_str(&format!("2026-12-{day:02};customer-{customer};{cents}\n"));
            }
        }
    }
    text
}
