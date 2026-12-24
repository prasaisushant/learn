/// The price of several cups, rounded up to ten cents.
fn total(cups: u32, cents: u32) -> u32 {
    round(cups * cents)
}

fn round(cents: u32) -> u32 {
    cents.next_multiple_of(10)
}

/// The beans of a branch.
struct Stock {
    name: String,
    grams: u32,
}

#[derive(Debug, PartialEq)]
struct Shortage {
    missing: u32,
}

impl Stock {
    fn new(name: &str, grams: u32) -> Self {
        Self {
            name: name.to_string(),
            grams,
        }
    }

    fn name(&self) -> &str {
        &self.name
    }

    fn grams(&self) -> u32 {
        self.grams
    }

    /// Takes beans out, or nothing at all.
    fn take(&mut self, grams: u32) -> Result<(), Shortage> {
        match self.grams.checked_sub(grams) {
            Some(rest) => {
                self.grams = rest;
                Ok(())
            }
            None => Err(Shortage {
                missing: grams - self.grams,
            }),
        }
    }
}

fn line(stock: &Stock) -> String {
    format!("{:<10}{:>6} g", stock.name(), stock.grams())
}

/// One line for each branch, and the sum.
fn report(stocks: &[Stock]) -> String {
    let mut text: String = stocks.iter().map(|s| line(s) + "\n").collect();
    let sum: u32 = stocks.iter().map(|s| s.grams()).sum();
    text.push_str(&format!("{:<10}{sum:>6} g\n", "all"));
    text
}

fn main() {
    let mut stocks = [Stock::new("station", 1200), Stock::new("harbour", 90)];
    for stock in &mut stocks {
        if let Err(shortage) = stock.take(100) {
            println!("{}: {} g are missing", stock.name(), shortage.missing);
        }
    }
    print!("{}", report(&stocks));
    println!("3 cups: {}", total(3, 415));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prices_are_rounded_up() {
        assert_eq!(round(1241), 1250);
        assert_eq!(round(1250), 1250);
    }

    #[test]
    fn a_shortage_takes_nothing() {
        let mut stock = Stock::new("x", 90);
        assert_eq!(stock.take(100), Err(Shortage { missing: 10 }));
        assert_eq!(stock.grams, 90);
    }

    #[test]
    fn a_line_has_columns() {
        assert_eq!(line(&Stock::new("x", 5)), "x              5 g");
    }
}
