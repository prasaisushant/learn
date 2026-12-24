/// For each drink that was ordered: how many different guests have ordered it.
/// Sorted by the name of the drink. An order is (guest, drink).
pub fn guests_per_drink(orders: &[(u32, String)]) -> Vec<(String, usize)> {
    let mut result: Vec<(String, Vec<u32>)> = Vec::new();
    for (guest, drink) in orders.to_vec() {
        match result.iter_mut().find(|(name, _)| *name == drink) {
            Some((_, guests)) => {
                if !guests.contains(&guest) {
                    guests.push(guest);
                }
            }
            None => result.push((drink, vec![guest])),
        }
    }
    result.sort();
    result.into_iter().map(|(drink, guests)| (drink, guests.len())).collect()
}
