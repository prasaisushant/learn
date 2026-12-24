pub fn run() -> String {
    let mut numbers = vec![1, 2, 3, 4];
    for n in &numbers {
        if n % 2 == 0 {
            numbers.push(n * 10);
        }
    }
    format!("{numbers:?}")
}
