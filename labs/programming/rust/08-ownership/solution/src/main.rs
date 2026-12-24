struct Bell(&'static str);

impl Drop for Bell {
    fn drop(&mut self) {
        println!("{} rings", self.0);
    }
}

fn main() {
    // Part 1: a guest
    let cups = 3;
    let same_cups = cups; // copy
    let guest = String::from("Ada");
    let label = &guest; // no move any more, only lent
    println!("{guest} has {cups} cups, label {label}, {same_cups}");

    // Part 2: a list
    let drinks = vec![String::from("Latte"), String::from("Tea")];
    for drink in &drinks {
        println!("- {drink}");
    }
    println!("{} drinks", drinks.len());

    // Part 3: a function that only looks
    let order = String::from("Mocha");
    brew(&order);
    println!("{order} is ready");

    // Part 4: the name stays in the list, and we need our own
    let mut names = vec![String::from("Ben"), String::from("Cleo")];
    let first = names[0].clone(); // clone
    names.push(String::from("Dan"));
    println!("{first} was first, {names:?}");

    // Part 5: the bells
    let _first = Bell("first");
    let second = Bell("second");
    let _third = Bell("third");
    drop(second); // move
    println!("closing time");
}

fn brew(order: &str) {
    println!("brewing {order}");
}
