//! A queue with a fixed size. If it is full, the oldest element makes room for the new one.
#![deny(clippy::undocumented_unsafe_blocks)]

use std::mem::MaybeUninit;

/// Invariants:
/// 1. `start < N` and `length <= N`.
/// 2. The `length` places from `start` on are initialised (after the last place, it goes on
///    with place 0). All others are not.
pub struct Ring<T, const N: usize> {
    places: Box<[MaybeUninit<T>; N]>,
    /// The address for the driver of the printer.
    address: *const MaybeUninit<T>,
    start: usize,
    length: usize,
}

impl<T, const N: usize> Ring<T, N> {
    pub fn new() -> Self {
        assert!(N > 0, "a ring needs at least one place");
        let places = Box::new([const { MaybeUninit::uninit() }; N]);
        Ring {
            address: places.as_ptr(),
            places,
            start: 0,
            length: 0,
        }
    }

    pub fn len(&self) -> usize {
        self.length
    }

    /// The printer reads directly from here.
    pub fn address(&self) -> *const MaybeUninit<T> {
        self.address
    }

    pub fn is_empty(&self) -> bool {
        self.length == 0
    }

    /// Adds `value` at the end. If the ring is full, the oldest element is thrown away.
    pub fn push_back(&mut self, value: T) {
        if self.length == N {
            drop(self.pop_front());
        }
        let place = (self.start + self.length) % N;
        self.places[place].write(value);
        self.length += 1;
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
        let (start, length) = (self.start, self.length);
        self.length = 0;
        for n in 0..length {
            // SAFETY: these places were initialised (2). `length` is 0 by now, so they count
            // as empty, and nobody drops them a second time.
            unsafe { self.places[(start + n) % N].assume_init_drop() };
        }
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

// SAFETY: the ring owns its elements alone. The address is only passed on, we never use it.
unsafe impl<T: Send, const N: usize> Send for Ring<T, N> {}
