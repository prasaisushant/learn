use std::io;

const COUNT: usize = 200_000;

fn main() {
    let mut values: Vec<u32> = Vec::with_capacity(COUNT);
    let mut moves = 0;
    let mut last = values.capacity();

    for n in 0..COUNT {
        values.push(value(n));
        if values.capacity() != last {
            last = values.capacity();
            moves += 1;
        }
    }
    println!("{} values, {moves} moves", values.len());

    values.truncate(10);
    values.shrink_to_fit();
    println!("kept {}, capacity {}", values.len(), values.capacity());

    // With the argument "wait", you can look at the program with ps.
    if std::env::args().nth(1).as_deref() == Some("wait") {
        println!("Press Enter.");
        io::stdin().read_line(&mut String::new()).unwrap();
    }
}

/// Stands for the sensor.
fn value(n: usize) -> u32 {
    let n = u32::try_from(n).unwrap();
    20 + n % 7
}
