// Story: `longest` gives back a view of its own variable.
// Owner: the caller owns the names.
// Repair: keep a view of the best name, no copy.
fn longest(names: &[String]) -> &str {
    let mut best = "";
    for name in names {
        if name.len() > best.len() {
            best = name;
        }
    }
    best
}

pub fn run() -> String {
    let names = vec!["Ada".to_string(), "Maximiliane".to_string()];
    longest(&names).to_string()
}
