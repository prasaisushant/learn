/// The first `max` letters of a name, for the small display.
pub fn short(name: &str, max: usize) -> &str {
    match name.char_indices().nth(max) {
        Some((end, _)) => &name[..end],
        None => name,
    }
}

/// The average price in cents. `None` if there is nothing.
pub fn average(prices: &[u32]) -> Option<u32> {
    let sum: u64 = prices.iter().map(|&p| u64::from(p)).sum();
    let average = sum.checked_div(prices.len() as u64)?;
    u32::try_from(average).ok()
}

/// How much the guest gets back. `None` if it isn't enough.
pub fn change(paid: u32, price: u32) -> Option<u32> {
    paid.checked_sub(price)
}
