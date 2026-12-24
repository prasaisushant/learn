/// The price of several cups, rounded up to ten cents.
pub fn total(cups: u32, cents: u32) -> u32 {
    round(cups * cents)
}

fn round(cents: u32) -> u32 {
    cents.next_multiple_of(10)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prices_are_rounded_up() {
        assert_eq!(round(1241), 1250);
        assert_eq!(round(1250), 1250);
    }
}
this is nonsense and nobody complains
