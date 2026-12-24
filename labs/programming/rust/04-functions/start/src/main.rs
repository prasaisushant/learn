fn main() {
    let cents = 1250;
    let cakes = 1;
    let points = cents / 100 + cakes * 5;
    println!("{:<8}{:>4} points", "Ada", points);

    let cents = 8840;
    let cakes = 3;
    let points = cents / 100 + cakes * 5;
    println!("{:<8}{:>4} points", "Ben", points);

    let cents = 350;
    let cakes = 0;
    let points = cents / 100 + cakes * 5;
    println!("{:<8}{:>4} points", "Cleo", points);

    let cents = 9510;
    let cakes = 1;
    let points = cents / 100 + cakes * 5;
    println!("{:<8}{:>4} points", "Dan", points);
}
