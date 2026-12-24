use std::collections::HashMap;
use std::io::{self, BufRead};

/// The n addresses with the most lines in the log, the largest first.
/// With the same number, the address decides, in the order of the alphabet.
/// The address is the first word of a line. Empty lines don't count.
pub fn top(log: impl BufRead, n: usize) -> io::Result<Vec<(String, u32)>> {
    let mut seen: HashMap<String, u32> = HashMap::new();
    for line in log.lines() {
        let line = line?;
        let Some(address) = line.split_whitespace().next() else { continue };
        match seen.get_mut(address) {
            Some(count) => *count += 1,
            None => {
                seen.insert(address.to_string(), 1);
            }
        }
    }
    let mut all: Vec<(String, u32)> = seen.into_iter().collect();
    all.sort_unstable_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    all.truncate(n);
    Ok(all)
}
