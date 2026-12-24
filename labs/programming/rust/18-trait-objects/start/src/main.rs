struct Order {
    drink: String,
    cups: u32,
    hour: u32,
}

fn main() {
    let text = std::fs::read_to_string("rules.txt").expect("rules.txt is part of the lab");
    for line in text.lines() {
        println!("rule: {line}");
    }
    for (drink, cups, hour) in [
        ("latte", 3, 9),
        ("latte", 3, 12),
        ("tea", 12, 15),
        ("cola", 1, 8),
        ("mocha", 10, 23),
    ] {
        let order = Order {
            drink: drink.to_string(),
            cups,
            hour,
        };
        println!("{} {} at {}", order.cups, order.drink, order.hour);
    }
}
