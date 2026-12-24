fn main() {
    let mut total = 0;
    {
        let cups = 12;
        total += cups * 350;
    }
    {
        let teas = 5;
        total += teas * 280;
    }
    println!("Total: {}.{:02}", total / 100, total % 100);
}
