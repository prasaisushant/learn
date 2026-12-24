// Story: the loop reads the list while `push` changes it.
// Owner: `numbers`.
// Repair: collect first, add afterwards.
pub fn run() -> String {
    let mut numbers = vec![1, 2, 3, 4];
    let mut extra = Vec::new();
    for n in &numbers {
        if n % 2 == 0 {
            extra.push(n * 10);
        }
    }
    numbers.extend(extra);
    format!("{numbers:?}")
}
