fn main() {
    let mut orders = Vec::new();
    for n in 1..=1_000_000 {
        orders.push(format!("Order number {n}"));
    }

    let long = count_long(orders.clone());

    let mut letters = 0;
    for order in orders.clone() {
        letters += order.len();
    }

    let mut archive = Vec::new();
    for order in &orders {
        archive.push(order.to_string());
    }
    println!("{long} long, {letters} letters, {} archived", archive.len());
}

fn count_long(orders: Vec<String>) -> usize {
    let mut count = 0;
    for order in orders {
        if order.len() > 18 {
            count += 1;
        }
    }
    count
}
