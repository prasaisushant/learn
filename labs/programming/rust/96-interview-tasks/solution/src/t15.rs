use std::collections::HashMap;

/// For each drink that was ordered: how many different guests have ordered it.
/// Sorted by the name of the drink. An order is (guest, drink).
pub fn guests_per_drink(orders: &[(u32, String)]) -> Vec<(String, usize)> {
    let mut guests: HashMap<&str, Vec<u32>> = HashMap::new();
    for (guest, drink) in orders {
        guests.entry(drink).or_default().push(*guest);
    }
    let mut result: Vec<(String, usize)> = guests
        .into_iter()
        .map(|(drink, mut ids)| {
            ids.sort_unstable();
            ids.dedup();
            (drink.to_string(), ids.len())
        })
        .collect();
    result.sort_unstable();
    result
}
