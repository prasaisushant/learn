#[derive(Debug, Clone, Copy)]
struct Cents(u64);

impl Cents {
    fn new(euros: u32, cents: u8) -> Self {
        Cents(u64::from(euros) * 100 + u64::from(cents))
    }
}

impl std::fmt::Display for Cents {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}.{:02}", self.0 / 100, self.0 % 100)
    }
}

fn total(items: &[(u32, Cents)]) -> Cents {
    Cents(
        items
            .iter()
            .map(|(count, price)| u64::from(*count) * price.0)
            .sum(),
    )
}

/// The old cash desk stores the total in two bytes. Larger totals cannot be sent.
fn export(total: Cents) -> String {
    match u16::try_from(total.0) {
        Ok(n) => format!("{n:04X}"),
        Err(_) => format!("cannot be exported: {total} is more than 655.35"),
    }
}

fn main() {
    let small = total(&[(2, Cents::new(4, 20)), (1, Cents::new(2, 80))]);
    println!("small: {small} {}", export(small));
    let wedding = total(&[(100, Cents::new(4, 50)), (50, Cents::new(5, 0))]);
    println!("wedding: {wedding} {}", export(wedding));
    let machine = total(&[(1, Cents::new(2499, 0))]);
    println!("machine: {machine} {}", export(machine));
}
