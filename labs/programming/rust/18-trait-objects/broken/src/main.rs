#[derive(Debug, Clone, Copy)]
struct Cents(u16);

impl Cents {
    fn from_euros(euros: f64) -> Self {
        Cents((euros * 100.0).round() as u32 as u16)
    }
}

impl std::fmt::Display for Cents {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}.{:02}", self.0 / 100, self.0 % 100)
    }
}

fn total(items: &[(u32, Cents)]) -> Cents {
    let sum: u32 = items
        .iter()
        .map(|(count, price)| count * price.0 as u32)
        .sum();
    Cents(sum as u16)
}

/// The old cash desk stores the total in two bytes.
fn export(total: Cents) -> String {
    format!("{:04X}", total.0)
}

fn main() {
    let small = total(&[(2, Cents::from_euros(4.2)), (1, Cents::from_euros(2.8))]);
    println!("small: {small} {}", export(small));
    let wedding = total(&[(100, Cents::from_euros(4.5)), (50, Cents::from_euros(5.0))]);
    println!("wedding: {wedding} {}", export(wedding));
    let machine = total(&[(1, Cents::from_euros(2499.0))]);
    println!("machine: {machine} {}", export(machine));
}
