/// Somebody is in the shop from `from` to `to`, in hours. `to` is not included.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shift {
    pub from: u32,
    pub to: u32,
}

/// The times in which at least one person is there, sorted, and as few as possible:
/// 8-12 and 12-15 become 8-15.
pub fn merge(shifts: &[Shift]) -> Vec<Shift> {
    todo!()
}
