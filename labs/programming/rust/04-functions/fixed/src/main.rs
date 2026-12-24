fn main() {
    let cups = 8;
    let cents = 350;
    println!("Goods:    {}", total(cups, cents));
    println!("Delivery: {}", delivery(cups));
}

/// From 20 cups on, 10 percent are taken off.
fn total(cups: u32, cents: u32) -> u32 {
    let full = cups * cents;
    let discount = if cups >= 20 { full / 10 } else { 0 };
    full - discount
}

/// 490 cents, free from 20 cups on.
fn delivery(cups: u32) -> u32 {
    if cups < 20 { 490 } else { 0 }
}
