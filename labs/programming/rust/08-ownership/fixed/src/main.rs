fn main() {
    let mut orders = Vec::new();
    for n in 1..=1_000_000 {
        orders.push(format!("Order number {n}"));
    }

    let long = count_long(&orders);

    let mut letters = 0;
    for order in &orders {
        letters += order.len();
    }

    let archive = orders;
    println!("{long} long, {letters} letters, {} archived", archive.len());
}

fn count_long(orders: &[String]) -> usize {
    let mut count = 0;
    for order in orders {
        if order.len() > 18 {
            count += 1;
        }
    }
    count
}
