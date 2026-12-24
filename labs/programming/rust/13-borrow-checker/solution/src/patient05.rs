// Story: `if let` takes the name out, and `guest` is printed later.
// Owner: `guest`.
// Repair: only look: `&guest`.
pub fn run() -> String {
    let guest = Some("Ada".to_string());
    let mut length = 0;
    if let Some(name) = &guest {
        length = name.len();
    }
    format!("{guest:?} {length}")
}
