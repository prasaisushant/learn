use std::fmt;

// Before, everything here worked for `f64`.

fn largest<T>(items: &[T]) -> T {
    let mut best = items[0];
    for item in items {
        if *item > best {
            best = *item;
        }
    }
    best
}

fn mean<T>(items: &[T]) -> f64 {
    let sum: f64 = items.iter().sum();
    sum / items.len() as f64
}

impl<T> fmt::Display for Vec<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        for item in self {
            write!(f, "[{item}]")?;
        }
        Ok(())
    }
}

fn main() {
    let degrees = vec![91.5, 93.0, 92.1];
    let cups = vec![310_u32, 295, 402];
    println!("{degrees} {} {:.1}", largest(&degrees), mean(&degrees));
    println!("{cups} {} {:.1}", largest(&cups), mean(&cups));
}
