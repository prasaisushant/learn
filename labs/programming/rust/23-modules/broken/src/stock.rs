mod stock {
    /// The beans of a branch.
    pub struct Stock {
        name: String,
        pub grams: u32,
    }

    #[derive(Debug, PartialEq)]
    pub struct Shortage {
        pub missing: u32,
    }

    impl Stock {
        pub fn new(name: &str, grams: u32) -> Self {
            Self {
                name: name.to_string(),
                grams,
            }
        }

        pub fn name(&self) -> &str {
            &self.name
        }

        pub fn grams(&self) -> u32 {
            self.grams
        }

        /// Takes beans out, or nothing at all.
        pub fn take(&mut self, grams: u32) -> Result<(), Shortage> {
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

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn a_shortage_takes_nothing() {
            let mut stock = Stock::new("x", 90);
            assert_eq!(stock.take(100), Err(Shortage { missing: 10 }));
            assert_eq!(stock.grams, 90);
        }
    }
}
