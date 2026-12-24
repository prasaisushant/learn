// Reads the sales of the day (`drink cents`), adds them up and writes the export.

fn read_sales() -> String {
    std::fs::read_to_string("sales.txt").unwrap_or_default()
}

fn export(text: &str) -> String {
    let mut sum = 0;
    let mut count = 0;
    for row in text.lines() {
        let Some(cents) = row
            .split(' ')
            .next_back()
            .and_then(|c| c.parse::<u32>().ok())
        else {
            continue;
        };
        sum += cents;
        count += 1;
    }
    format!("{count} sales, {sum} cents\n")
}

fn main() {
    let sales = read_sales();
    let _ = std::fs::write("export.txt", export(&sales));
    println!("export finished");
}
