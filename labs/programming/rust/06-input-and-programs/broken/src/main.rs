use std::io;

fn main() {
    let mut sum = 0;
    let mut count = 0;
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let degrees: i32 = line.trim().parse().unwrap_or(0);
        sum += degrees;
        count += 1;
    }
    println!("{count} values, average {}", sum / count);
}
