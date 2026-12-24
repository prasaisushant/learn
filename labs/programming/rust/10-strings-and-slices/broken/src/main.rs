const LOG: [&str; 5] = [
    "2026-12-24 08:41:07 station: ready",
    "2026-12-24 08:41:09 airport: orders: José, Ada",
    "restart",
    "2026-12-24 08:42:11 harbour: café closed",
    "2026-12-24 08:43:00 market: ok",
];

fn main() {
    for line in LOG {
        let time = &line[11..16];
        let text = match line.split_once(": ") {
            Some((_, text)) => shorten(text),
            None => shorten(line),
        };
        println!("|{}{}|{time}|", text, " ".repeat(15 - text.len()));
    }
}

/// At most 12 characters.
fn shorten(text: &str) -> &str {
    if text.len() > 12 { &text[..12] } else { text }
}
