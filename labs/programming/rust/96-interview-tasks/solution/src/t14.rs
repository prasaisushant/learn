/// Two elements at once, both for changing. `None` if they are the same or don't exist.
pub fn pair_mut<T>(items: &mut [T], a: usize, b: usize) -> Option<(&mut T, &mut T)> {
    if a == b || a >= items.len() || b >= items.len() {
        return None;
    }
    let start = items.as_mut_ptr();
    // SAFETY: Both positions are inside the slice, and they are different, so the two
    // references never point at the same element. `items` stays borrowed for as long as they live.
    unsafe { Some((&mut *start.add(a), &mut *start.add(b))) }
}
