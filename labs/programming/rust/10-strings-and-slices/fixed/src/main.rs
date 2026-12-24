const LOG: [&str; 5] = [
    "2026-12-24 08:41:07 station: ready",
    "2026-12-24 08:41:09 airport: orders: José, Ada",
    "restart",
    "2026-12-24 08:42:11 harbour: café closed",
    "2026-12-24 08:43:00 market: ok",
];

fn main() {
    for line in LOG {
        let time = line.get(11..16).unwrap_or("--:--");
        let text = match line.split_once(": ") {
            Some((_, text)) => shorten(text),
            None => shorten(line),
        };
        println!("|{text:<15}|{time}|");
    }
}

/// At most 12 characters.
fn shorten(text: &str) -> String {
    text.chars().take(12).collect()
}
