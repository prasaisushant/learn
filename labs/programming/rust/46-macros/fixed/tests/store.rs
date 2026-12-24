use macros::{largest, measure};

struct Store {
    cups: i32,
}

impl Store {
    /// Takes one cup out, and says how many are left.
    fn take_cup(&mut self) -> i32 {
        self.cups -= 1;
        self.cups
    }
}

#[test]
fn takes_exactly_one_cup() {
    let mut store = Store { cups: 10 };
    assert_eq!(measure!("cups left", store.take_cup()), 9);
    assert_eq!(store.cups, 9);
}

#[test]
fn the_largest_one() {
    assert_eq!(largest!(3, 9, 4), 9);
    // In the freezer, all numbers are below zero.
    assert_eq!(largest!(-18, -21, -19), -18);
}
