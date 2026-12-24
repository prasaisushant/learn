//! A queue with a fixed size. If it is full, the oldest element makes room for the new one.
#![deny(clippy::undocumented_unsafe_blocks)]

use std::mem::MaybeUninit;

/// Invariants:
/// 1. `start < N` and `length <= N`.
/// 2. The `length` places from `start` on are initialised (after the last place, it goes on
///    with place 0). All others are not.
pub struct Ring<T, const N: usize> {
    places: [MaybeUninit<T>; N],
    start: usize,
    length: usize,
}

impl<T, const N: usize> Ring<T, N> {
    pub fn new() -> Self {
        assert!(N > 0, "a ring needs at least one place");
        Ring {
            places: [const { MaybeUninit::uninit() }; N],
            start: 0,
            length: 0,
        }
    }

    pub fn len(&self) -> usize {
        self.length
    }

    pub fn is_empty(&self) -> bool {
        self.length == 0
    }

    /// Adds `value` at the end. If the ring is full, the oldest element is given back.
    pub fn push_back(&mut self, value: T) -> Option<T> {
        let oldest = if self.length == N {
            self.pop_front()
        } else {
            None
        };
        let place = (self.start + self.length) % N;
        self.places[place].write(value);
        self.length += 1;
        oldest
    }

    /// Takes the oldest element out.
    pub fn pop_front(&mut self) -> Option<T> {
        if self.length == 0 {
            return None;
        }
        let place = self.start;
        self.start = (self.start + 1) % N;
        self.length -= 1;
        // SAFETY: the ring was not empty, so `place` was initialised (2). Since `start` and
        // `length` have moved on, it counts as empty now. Nobody reads or drops it again.
        Some(unsafe { self.places[place].assume_init_read() })
    }

    /// From the oldest to the newest.
    pub fn iter(&self) -> impl Iterator<Item = &T> {
        (0..self.length).map(|n| {
            let place = (self.start + n) % N;
            // SAFETY: `n < length`, so this place is initialised (2). `&self` prevents changes.
            unsafe { self.places[place].assume_init_ref() }
        })
    }

    /// Drops all elements.
    pub fn clear(&mut self) {
        while self.pop_front().is_some() {}
    }
}

impl<T, const N: usize> Default for Ring<T, N> {
    fn default() -> Self {
        Self::new()
    }
}

/// `MaybeUninit` never drops anything by itself.
impl<T, const N: usize> Drop for Ring<T, N> {
    fn drop(&mut self) {
        self.clear();
    }
}
