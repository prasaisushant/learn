fn delete(name: &str) {
    println!("deleted {name}");
}

fn main() {
    let old = ["a.log", "b.log"];
    old.iter().map(|name| delete(name));

    let good = "# seconds per cup\n# station\n31\n25\n34\n";
    println!("{}", evaluate(good));
    let damaged = "# seconds per cup\n31\n2?\n34\n";
    println!("{}", evaluate(damaged));
}

fn evaluate(text: &str) -> String {
    let mut lines = text.lines();
    let head = lines.by_ref().take_while(|l| l.starts_with('#')).count();
    let sum: u32 = lines.filter_map(|l| l.parse::<u32>().ok()).sum();
    format!("{head} comments, {sum} seconds")
}
