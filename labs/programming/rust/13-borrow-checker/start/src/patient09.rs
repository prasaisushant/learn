pub fn run() -> String {
    let mut log = String::new();
    let mut note = |text: &str| {
        log.push_str(text);
        log.push(' ');
    };
    note("open");
    let length = log.len();
    note("closed");
    format!("{log}{length}")
}
