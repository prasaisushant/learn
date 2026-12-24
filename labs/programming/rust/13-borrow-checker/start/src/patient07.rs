fn longest(names: &[String]) -> &String {
    let mut best = String::new();
    for name in names {
        if name.len() > best.len() {
            best = name.clone();
        }
    }
    &best
}

pub fn run() -> String {
    let names = vec!["Ada".to_string(), "Maximiliane".to_string()];
    longest(&names).to_string()
}
