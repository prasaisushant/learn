const BONUS_FROM: u32 = 100;
const BONUS: u32 = 10;

fn main() {
    print_guest("Ada", 1250, 1);
    print_guest("Ben", 8840, 3);
    print_guest("Cleo", 350, 0);
    print_guest("Dan", 9510, 1);
}

fn print_guest(name: &str, cents: u32, cakes: u32) {
    println!("{:<8}{:>4} points", name, points(cents, cakes));
}

/// One point per whole euro, five per cake, and a bonus from 100 points on.
fn points(cents: u32, cakes: u32) -> u32 {
    let points = cents / 100 + cakes * 5;
    if points >= BONUS_FROM {
        points + BONUS
    } else {
        points
    }
}
