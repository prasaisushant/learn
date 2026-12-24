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
        todo!()
    }

    /// Takes the oldest element out.
    pub fn pop_front(&mut self) -> Option<T> {
        todo!()
    }

    /// From the oldest to the newest.
    pub fn iter(&self) -> impl Iterator<Item = &T> {
        std::iter::empty() // TODO
    }

    /// Drops all elements.
    pub fn clear(&mut self) {
        todo!()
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
        // TODO
    }
}
