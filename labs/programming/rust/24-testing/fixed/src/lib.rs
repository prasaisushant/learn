use std::collections::HashMap;
use std::io;
use std::path::Path;

/// One line for each drink, sorted by name.
pub fn render(sold: &HashMap<String, u32>) -> String {
    let mut rows: Vec<_> = sold.iter().collect();
    rows.sort();
    rows.iter()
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

    /// Each test gets its own file. It is deleted at the end, also after a failure.
    struct TestFile(PathBuf);

    impl TestFile {
        fn new(test: &str) -> Self {
            let name = format!("report-{test}-{}.txt", std::process::id());
            Self(std::env::temp_dir().join(name))
        }
    }

    impl Drop for TestFile {
        fn drop(&mut self) {
            let _ = std::fs::remove_file(&self.0);
        }
    }

    #[test]
    fn one_drink() {
        let file = TestFile::new("one_drink");
        let sold = HashMap::from([("Tea".to_string(), 3)]);
        save(&file.0, &sold).unwrap();
        assert_eq!(std::fs::read_to_string(&file.0).unwrap(), "Tea 3\n");
    }

    #[test]
    fn nothing_sold() {
        let file = TestFile::new("nothing_sold");
        save(&file.0, &HashMap::new()).unwrap();
        assert_eq!(std::fs::read_to_string(&file.0).unwrap(), "");
    }

    #[test]
    fn two_drinks() {
        let sold = HashMap::from([("Latte".to_string(), 1), ("Tea".to_string(), 3)]);
        assert_eq!(render(&sold), "Latte 1\nTea 3\n");
    }
}
