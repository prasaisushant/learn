use std::hint::black_box;

fn main() {
    let buffer = vec![0_u8; 16 * 1024 * 1024];
    println!("buffer: {} MB", black_box(&buffer).len() / 1024 / 1024);

    let mut history = Vec::new();
    for n in 1..=1000 {
        history.push(format!("log line {n}"));
        if history.len() > 5 {
            history.remove(0);
        }
    }
    println!(
        "kept {} lines, the oldest is {:?}",
        history.len(),
        history[0]
    );
}
