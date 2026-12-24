fn delete(name: &str) {
    println!("deleted {name}");
}

fn main() {
    for name in ["a.log", "b.log"] {
        delete(name);
    }

    let good = "# seconds per cup\n# station\n31\n25\n34\n";
    println!("{}", evaluate(good));
    let damaged = "# seconds per cup\n31\n2?\n34\n";
    println!("{}", evaluate(damaged));
}

fn evaluate(text: &str) -> String {
    let mut lines = text.lines().peekable();
    let mut head = 0;
    while lines.next_if(|l| l.starts_with('#')).is_some() {
        head += 1;
    }
    match lines.map(|l| l.parse::<u32>()).sum::<Result<u32, _>>() {
        Ok(sum) => format!("{head} comments, {sum} seconds"),
        Err(problem) => format!("{head} comments, but a bad line: {problem}"),
    }
}
