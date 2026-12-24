use performance::{make_log, quick, slow};
use std::hint::black_box;
use std::time::Instant;

fn best<T>(mut work: impl FnMut() -> T) -> f64 {
    (0..3).fold(f64::INFINITY, |best, _| {
        let start = Instant::now();
        black_box(work());
        best.min(start.elapsed().as_secs_f64() * 1000.0)
    })
}

fn main() {
    let text = make_log(500_000, 1_000, 42);
    let old = best(|| slow::top_customers(black_box(&text), 10));
    let new = best(|| quick::top_customers(black_box(&text), 10));
    println!("slow  {old:>8.1} ms");
    println!("quick {new:>8.1} ms, {:.1} times quicker", old / new);
}
