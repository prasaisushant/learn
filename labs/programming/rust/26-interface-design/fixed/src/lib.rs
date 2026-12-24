//! Gift cards. A new card has 5 to 100 euros, and no card ever has more than 100.

use balance::Balance;

#[derive(Debug, PartialEq)]
pub enum Problem {
    NotAllowed(u32),
    TooLittle(u32),
}

/// A module of its own, so that nobody gets past the checks, not even `Card`.
mod balance {
    use super::Problem;

    const LIMIT: u32 = 10_000;

    /// Cents on a card, never more than the limit.
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct Balance(u32);

    impl Balance {
        pub fn new(cents: u32) -> Result<Self, Problem> {
            if cents > LIMIT {
                return Err(Problem::NotAllowed(cents));
            }
            Ok(Self(cents))
        }

        pub fn cents(self) -> u32 {
            self.0
        }

        pub fn take(self, price: u32) -> Result<Self, Problem> {
            let left = self.0.checked_sub(price);
            left.map(Self).ok_or(Problem::TooLittle(self.0))
        }

        pub fn add(self, cents: u32) -> Result<Self, Problem> {
            Self::new(self.0.saturating_add(cents))
        }
    }
}

pub struct Card {
    balance: Balance,
}

impl Card {
    pub fn new(cents: u32) -> Result<Self, Problem> {
        if cents < 500 {
            return Err(Problem::NotAllowed(cents));
        }
        Ok(Self {
            balance: Balance::new(cents)?,
        })
    }

    pub fn cents(&self) -> u32 {
        self.balance.cents()
    }

    /// Pays, and gives back what is left.
    pub fn pay(&mut self, price: u32) -> Result<u32, Problem> {
        self.balance = self.balance.take(price)?;
        Ok(self.cents())
    }

    /// Puts money on the card, and gives back the new balance.
    pub fn add(&mut self, cents: u32) -> Result<u32, Problem> {
        self.balance = self.balance.add(cents)?;
        Ok(self.cents())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_card_never_pays_more_than_it_has() {
        let mut card = Card::new(2_000).expect("20 euros are allowed");
        assert_eq!(card.pay(450), Ok(1_550));
        assert_eq!(card.pay(2_050), Err(Problem::TooLittle(1_550)));
        assert_eq!(card.cents(), 1_550);
    }

    #[test]
    fn a_present_must_not_go_over_the_limit() {
        let mut card = Card::new(9_900).expect("99 euros are allowed");
        assert_eq!(card.add(200), Err(Problem::NotAllowed(10_100)));
        assert_eq!(card.add(100), Ok(10_000));
    }

    #[test]
    fn amounts_are_checked() {
        for bad in [0, 499, 10_001] {
            assert_eq!(Card::new(bad).err(), Some(Problem::NotAllowed(bad)));
        }
    }
}
