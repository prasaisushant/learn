// Story: `first` looks into the queue while an order is added.
// Owner: `queue`.
// Repair: other order of the lines, `first` is always at place 0.
pub fn run() -> String {
    let mut queue = vec!["Latte".to_string(), "Tea".to_string()];
    queue.push("Mocha".to_string());
    let first = &queue[0];
    format!("{first}, then {} more", queue.len() - 1)
}
