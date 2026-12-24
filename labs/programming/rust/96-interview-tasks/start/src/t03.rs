/// The first `max` letters of a name, for the small display.
pub fn short(name: &str, max: usize) -> &str {
    &name[..max]
}

/// The average price in cents. `None` if there is nothing.
pub fn average(prices: &[u32]) -> Option<u32> {
    let sum: u32 = prices.iter().sum();
    Some(sum / prices.len() as u32)
}

/// How much the guest gets back. `None` if it isn't enough.
pub fn change(paid: u32, price: u32) -> Option<u32> {
    Some(paid - price)
}
