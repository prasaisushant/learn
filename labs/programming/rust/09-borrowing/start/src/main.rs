fn main() {
    // Part 1
    let mut queue = vec![String::from("Latte"), String::from("Tea")];
    let first = &queue[0];
    queue.push(String::from("Mocha"));
    println!("first: {first}, waiting: {}", queue.len());

    // Part 2
    let mut prices = vec![220, 350, 420];
    for price in &prices {
        *price += 10;
    }
    println!("{prices:?}");

    // Part 3
    let mut cups = vec![2, 0, 0, 5];
    for (i, n) in cups.iter().enumerate() {
        if *n == 0 {
            cups.remove(i);
        }
    }
    println!("{cups:?}");

    // Part 4
    let mut shelves = vec![10, 4];
    move_bags(&mut shelves[1], &mut shelves[0]);
    println!("{shelves:?}");

    // Part 5
    println!("{}", label("Ada"));
}

fn move_bags(from: &mut u32, to: &mut u32) {
    *to += *from;
    *from = 0;
}

fn label(name: &str) -> &String {
    let text = format!("*** {name} ***");
    &text
}
