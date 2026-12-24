const DRINKS: [&str; 4] = ["Espresso", "Latte", "Tea", "Hot chocolate"];

fn main() {
    for drink in DRINKS {
        println!("- {drink}");
    }

    for stamps in [2, 5, 9, 10] {
        println!("{stamps} stamps: {}", reward(stamps));
    }

    for day in 1..=7 {
        if day == 7 {
            println!("day 7: closed");
            continue;
        }
        println!("day {day}: open");
    }
}

/// From 5 stamps on a cookie, from 10 on a coffee.
fn reward(stamps: u32) -> &'static str {
    match stamps {
        10.. => "coffee",
        5..=9 => "cookie",
        _ => "nothing yet",
    }
}
