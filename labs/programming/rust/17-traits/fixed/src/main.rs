use std::fmt;

/// A list that can be printed. An own type, because of the orphan rule.
struct Row<T>(Vec<T>);

fn largest<T: PartialOrd + Copy>(items: &[T]) -> Option<T> {
    let mut best = *items.first()?;
    for item in items {
        if *item > best {
            best = *item;
        }
    }
    Some(best)
}

fn mean<T: Into<f64> + Copy>(items: &[T]) -> f64 {
    let sum: f64 = items.iter().map(|item| (*item).into()).sum();
    sum / items.len() as f64
}

impl<T: fmt::Display> fmt::Display for Row<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        for item in &self.0 {
            write!(f, "[{item}]")?;
        }
        Ok(())
    }
}

fn report<T: PartialOrd + Copy + Into<f64> + fmt::Display>(row: &Row<T>) {
    if let Some(best) = largest(&row.0) {
        println!("{row} {best} {:.1}", mean(&row.0));
    }
}

fn main() {
    report(&Row(vec![91.5, 93.0, 92.1]));
    report(&Row(vec![310_u32, 295, 402]));
}
