use std::io;

fn main() {
    let mut sum = 0;
    let mut count = 0;
    for line in io::stdin().lines() {
        let line = line.unwrap();
        if let Ok(degrees) = line.trim().parse::<i32>() {
            sum += degrees;
            count += 1;
        }
    }
    if count == 0 {
        println!("no data");
    } else {
        println!("{count} values, average {}", sum / count);
    }
}
