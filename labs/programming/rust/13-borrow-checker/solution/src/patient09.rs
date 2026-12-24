// Story: the closure holds `log` for changing while `len` looks at it.
// Owner: `log` belongs to `run`.
// Repair: a function that borrows only during the call.
fn note(log: &mut String, text: &str) {
    log.push_str(text);
    log.push(' ');
}

pub fn run() -> String {
    let mut log = String::new();
    note(&mut log, "open");
    let length = log.len();
    note(&mut log, "closed");
    format!("{log}{length}")
}
