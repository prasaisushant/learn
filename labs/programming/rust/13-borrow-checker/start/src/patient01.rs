pub fn run() -> String {
    let mut queue = vec!["Latte".to_string(), "Tea".to_string()];
    let first = &queue[0];
    queue.push("Mocha".to_string());
    format!("{first}, then {} more", queue.len() - 1)
}
