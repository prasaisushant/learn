use std::collections::HashMap;
use std::io;
use std::path::Path;

/// One line for each drink.
pub fn render(sold: &HashMap<String, u32>) -> String {
    sold.iter()
        .map(|(name, n)| format!("{name} {n}\n"))
        .collect()
}

pub fn save(path: &Path, sold: &HashMap<String, u32>) -> io::Result<()> {
    std::fs::write(path, render(sold))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn file() -> PathBuf {
        PathBuf::from("target/report.txt")
    }

    #[test]
    fn one_drink() {
        let sold = HashMap::from([("Tea".to_string(), 3)]);
        save(&file(), &sold).unwrap();
       
        assert_eq!(std::fs::read_to_string(file()).unwrap(), "Tea 3\n");
    }

    #[test]
    fn nothing_sold() {
        save(&file(), &HashMap::new()).unwrap();
       
        assert_eq!(std::fs::read_to_string(file()).unwrap(), "");
    }

    #[test]
    fn two_drinks() {
        let sold = HashMap::from([("Latte".to_string(), 1), ("Tea".to_string(), 3)]);
        assert_eq!(render(&sold), "Latte 1\nTea 3\n");
    }
}
