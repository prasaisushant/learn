fn main() {
    // Part 1: first looked into the queue, push could move the queue,
    // and first was still used in the println. So take a copy.
    let mut queue = vec![String::from("Latte"), String::from("Tea")];
    let first = queue[0].clone();
    queue.push(String::from("Mocha"));
    println!("first: {first}, waiting: {}", queue.len());

    // Part 2: a view cannot change anything. Borrow for changing.
    let mut prices = vec![220, 350, 420];
    for price in &mut prices {
        *price += 10;
    }
    println!("{prices:?}");

    // Part 3: the loop read the list while remove changed it.
    let mut cups = vec![2, 0, 0, 5];
    cups.retain(|n| *n > 0);
    println!("{cups:?}");

    // Part 4: two writers for one list. Cut it into two parts.
    let mut shelves = vec![10, 4];
    let (left, right) = shelves.split_at_mut(1);
    move_bags(&mut right[0], &mut left[0]);
    println!("{shelves:?}");

    // Part 5: the function gave back a sign to its own variable.
    println!("{}", label("Ada"));
}

fn move_bags(from: &mut u32, to: &mut u32) {
    *to += *from;
    *from = 0;
}

fn label(name: &str) -> String {
    format!("*** {name} ***")
}
