use cafe::{Stock, report, total};

fn main() {
    let mut stocks = [Stock::new("station", 1200), Stock::new("harbour", 90)];
    for stock in &mut stocks {
        if let Err(shortage) = stock.take(100) {
            println!("{}: {} g are missing", stock.name(), shortage.missing);
        }
    }
    print!("{}", report(&stocks));
    println!("3 cups: {}", total(3, 415));
}
