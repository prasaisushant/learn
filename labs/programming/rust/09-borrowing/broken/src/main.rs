fn main() {
    let mut prices = vec![350, 1000, 2400, 1250];
    discount(prices.clone());
    prices.push(500);
    println!("{prices:?}");
}

/// 10 percent off for every order above 10 euros (1000 cents).
fn discount(prices: Vec<u32>) {
    for mut price in prices.clone() {
        if price >= 1000 {
            price -= price / 10;
        }
        let _ = price;
    }
}
