fn load(path: &str) -> u32 {
    let text = std::fs::read_to_string(path).unwrap();
    let mut seen: Vec<&str> = Vec::new();
    let mut sum = 0;
    for row in text.lines() {
        let (name, amount) = row.split_once(' ').unwrap();
        if seen.contains(&name) {
            panic!();
        }
        seen.push(name);
        sum += amount.parse::<u32>().unwrap();
    }
    sum
}

fn main() {
    let path = std::env::args().nth(1).unwrap_or("data/good.txt".to_string());
    println!("{path}: {}", load(&path));
}
