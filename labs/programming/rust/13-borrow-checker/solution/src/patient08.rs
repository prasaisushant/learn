// Story: two writers for the same list.
// Owner: `tanks`.
// Repair: `split_at_mut` shows that the parts do not overlap.
fn pour(from: &mut u32, to: &mut u32) {
    *to += *from;
    *from = 0;
}

pub fn run() -> String {
    let mut tanks = vec![30, 0, 12];
    let (left, right) = tanks.split_at_mut(1);
    pour(&mut left[0], &mut right[0]);
    format!("{tanks:?}")
}
