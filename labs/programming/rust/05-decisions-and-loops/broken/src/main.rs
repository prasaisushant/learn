const DRINKS: [&str; 4] = ["Espresso", "Latte", "Tea", "Hot chocolate"];

fn main() {
    for i in 0..DRINKS.len() - 1 {
        println!("- {}", DRINKS[i]);
    }

    for stamps in [2, 5, 9, 10] {
        println!("{stamps} stamps: {}", reward(stamps));
    }

    let mut day = 1;
    while day <= 7 {
        if day == 7 {
            println!("day 7: closed");
            continue;
        }
        println!("day {day}: open");
        day += 1;
    }
}

/// From 5 stamps on a cookie, from 10 on a coffee.
fn reward(stamps: u32) -> &'static str {
    match stamps {
        10.. => "coffee",
        6..=9 => "cookie",
        _ => "nothing yet",
    }
}
