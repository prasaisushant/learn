// Reads the sales of the day (`drink cents`), adds them up and writes the export.
use std::error::Error;

fn read(path: &str) -> Result<String, Box<dyn Error>> {
    std::fs::read_to_string(path).map_err(|e| format!("cannot read {path}: {e}").into())
}

fn export(text: &str) -> Result<String, Box<dyn Error>> {
    let mut sum = 0;
    let mut count = 0;
    for (i, row) in text.lines().enumerate() {
        let cents = row.split(' ').next_back().unwrap_or(row);
        let cents: u32 = cents
            .parse()
            .map_err(|e| format!("line {}: {cents:?}: {e}", i + 1))?;
        sum += cents;
        count += 1;
    }
    Ok(format!("{count} sales, {sum} cents\n"))
}

fn main() -> Result<(), Box<dyn Error>> {
    let sales = read("sales.csv")?;
    let result = export(&sales)?;
    std::fs::write("export.txt", &result)?;
    print!("export finished: {result}");
    Ok(())
}
