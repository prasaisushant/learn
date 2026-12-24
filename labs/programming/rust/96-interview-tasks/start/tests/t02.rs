use tasks::t02::{Shift, merge};

fn shifts(all: &[(u32, u32)]) -> Vec<Shift> {
    all.iter().map(|&(from, to)| Shift { from, to }).collect()
}

#[test]
fn merges() {
    for (input, want) in [
        (vec![], vec![]),
        (vec![(8, 12)], vec![(8, 12)]),
        (vec![(12, 15), (8, 12)], vec![(8, 15)]),
        (vec![(8, 9), (10, 11)], vec![(8, 9), (10, 11)]),
        (vec![(8, 18), (9, 10), (17, 19)], vec![(8, 19)]),
    ] {
        assert_eq!(merge(&shifts(&input)), shifts(&want), "input {input:?}");
    }
}
