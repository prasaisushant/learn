// Story: `trim` looks into a text that is freed at the semicolon.
// Owner: nobody.
// Repair: give the text its own `let`.
pub fn run() -> String {
    let text = "  latte ".to_uppercase();
    let word = text.trim();
    format!("[{word}]")
}
