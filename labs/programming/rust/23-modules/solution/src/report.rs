use crate::stock::Stock;

pub(crate) fn line(stock: &Stock) -> String {
    format!("{:<10}{:>6} g", stock.name(), stock.grams())
}

/// One line for each branch, and the sum.
pub fn report(stocks: &[Stock]) -> String {
    let mut text: String = stocks.iter().map(|s| line(s) + "\n").collect();
    let sum: u32 = stocks.iter().map(|s| s.grams()).sum();
    text.push_str(&format!("{:<10}{sum:>6} g\n", "all"));
    text
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_line_has_columns() {
        assert_eq!(line(&Stock::new("x", 5)), "x              5 g");
    }
}
