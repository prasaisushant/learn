//! The stock list of the café.
//!
//! Start with [`Stock::take`].

use std::collections::BTreeMap;

/// How much there is of each thing.
#[derive(Debug, Default)]
pub struct Stock {
    items: BTreeMap<String, u32>,
}

/// Why something cannot be taken.
#[derive(Debug, PartialEq)]
pub enum Problem {
    /// The café does not have such a thing.
    Unknown,
    /// There is less than wanted. The number says how much is left.
    TooLittle(u32),
}

impl Stock {
    /// Adds something, for example after a delivery.
    pub fn put(&mut self, name: &str, amount: u32) {
        *self.items.entry(name.to_string()).or_default() += amount;
    }

    /// Takes something out, and gives back how much is left.
    ///
    /// # Errors
    ///
    /// Gives a [`Problem`] if there is too little, or no such thing.
    pub fn take(&mut self, name: &str, amount: u32) -> Result<u32, Problem> {
        let left = self.items.get_mut(name).ok_or(Problem::Unknown)?;
        if *left < amount {
            return Err(Problem::TooLittle(*left));
        }
        *left -= amount;
        Ok(*left)
    }

    /// The names of all things of which there are fewer than `limit`.
    pub fn low(&self, limit: u32) -> Vec<&str> {
        self.items
            .iter()
            .filter(|(_, amount)| **amount < limit)
            .map(|(name, _)| name.as_str())
            .collect()
    }

    /// Is there nothing at all in the store?
    pub fn is_empty(&self) -> bool {
        self.items.values().all(|amount| *amount == 0)
    }
}

/// One line for the paper form of the supplier. The order of the values is that of the form.
#[expect(
    clippy::too_many_arguments,
    reason = "the same eight fields as on the paper form"
)]
pub fn form_line(
    shop: u32,
    day: u32,
    month: u32,
    year: u32,
    article: u32,
    amount: u32,
    price: u32,
    table: u32,
) -> String {
    format!("{shop};{day}.{month}.{year};{article};{amount};{price};{table}")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn put_and_take() {
        let mut stock = Stock::default();
        assert!(stock.is_empty());
        stock.put("beans", 5);
        stock.put("milk", 2);
        assert_eq!(stock.take("beans", 4), Ok(1));
        assert_eq!(stock.take("beans", 4), Err(Problem::TooLittle(1)));
        assert_eq!(stock.take("tea", 1), Err(Problem::Unknown));
        assert_eq!(stock.low(2), ["beans"]);
        assert!(!stock.is_empty());
    }

    #[test]
    fn line_for_the_supplier() {
        assert_eq!(
            form_line(1, 24, 12, 2026, 7, 3, 990, 0),
            "1;24.12.2026;7;3;990;0"
        );
    }
}
