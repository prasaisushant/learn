//! Writes a made-up log: `cargo run -r --example generate -- LINES > access.log`

use std::io::{self, BufWriter, Write};

/// A tiny random number generator (xorshift). The same start gives the same log.
struct Random(u64);

impl Random {
    fn below(&mut self, limit: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0 % limit
    }
}

fn main() -> io::Result<()> {
    let lines: u64 = std::env::args()
        .nth(1)
        .and_then(|a| a.parse().ok())
        .unwrap_or(1000);
    let mut random = Random(0x1234_5678_9abc_def1);
    let mut out = BufWriter::new(io::stdout().lock());
    for i in 0..lines {
        let second = i * 86_400 / lines;
        let (hour, minute, second) = (second / 3600, second / 60 % 60, second % 60);
        let mut address = format!("192.0.2.{}", random.below(250));
        let mut request = match random.below(100) {
            0..40 => "GET /".to_string(),
            40..70 => format!(
                "GET /menu?lang={}",
                ["en", "de", "fr"][random.below(3) as usize]
            ),
            70..85 => "GET /style.css".to_string(),
            85..97 => format!("GET /order/{}", random.below(lines * 10)),
            _ => "POST /order".to_string(),
        };
        let mut status = if random.below(1000) == 0 { 404 } else { 200 };
        let mut micros = 800 + random.below(12_000);
        if random.below(200) == 0 {
            micros += 300_000 + random.below(900_000);
        }
        // Something is wrong at night.
        if hour == 2 && random.below(10) < 3 {
            address = "203.0.113.9".to_string();
            request = "POST /names/free".to_string();
            status = 500;
            micros = 2_000_000 + random.below(500_000);
        }
        let bytes = 200 + random.below(9_000);
        writeln!(
            out,
            "{address} - - [23/Dec/2014:{hour:02}:{minute:02}:{second:02} +0000] \"{request} HTTP/1.1\" {status} {bytes} {}.{:06}",
            micros / 1_000_000,
            micros % 1_000_000,
        )?;
    }
    out.flush()
}
