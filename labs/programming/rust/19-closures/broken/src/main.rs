use std::collections::HashMap;

fn fetch(name: &str) -> u32 {
    println!("  the price service is asked for {name}");
    100 * name.len() as u32
}

fn main() {
    let mut calls = 0;
    let mut count = move || calls += 1;

    let mut known: HashMap<&str, u32> = HashMap::new();
    for name in ["Latte", "Tea", "Latte", "Latte", "Tea"] {
        let price = *known.entry(name).or_insert({
            count();
            fetch(name)
        });
        println!("{name}: {price}");
    }
    println!("{calls} calls");
}
