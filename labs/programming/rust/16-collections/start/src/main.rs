fn main() {
    let want = std::fs::read_to_string("want.txt").expect("want.txt is part of the lab");
    let have = std::fs::read_to_string("have.txt").expect("have.txt is part of the lab");
    println!("{} {}", want.lines().count(), have.lines().count());
}
