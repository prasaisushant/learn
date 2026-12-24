fn main() {
    let total = 0;
    {
        let cups = 12;
        let total = total + cups * 350;
    }
    {
        let teas = 5;
        let total = total + teas * 280;
    }
    println!("Total: {}.{:02}", total / 100, total % 100);
}
