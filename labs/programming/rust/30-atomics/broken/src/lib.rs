//! Seats for the concert in the café.

use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

pub struct Seats {
    free: AtomicU32,
}

impl Seats {
    pub fn new(n: u32) -> Self {
        Self {
            free: AtomicU32::new(n),
        }
    }

    /// Books one seat. Gives `false` if there is none left.
    pub fn book(&self) -> bool {
        if self.free.load(Relaxed) > 0 {
            std::hint::spin_loop();
            self.free.fetch_sub(1, Relaxed);
            return true;
        }
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Barrier;
    use std::thread;

    #[test]
    fn never_more_than_there_are() {
        // Many short evenings, since the mistake is rare.
        for _ in 0..3_000 {
            let seats = Seats::new(4);
            let start = Barrier::new(4);
            let sold: usize = thread::scope(|s| {
                let guests = [(); 4].map(|()| {
                    s.spawn(|| {
                        start.wait();
                        (0..3).filter(|_| seats.book()).count()
                    })
                });
                guests.into_iter().map(|g| g.join().unwrap()).sum()
            });
            assert_eq!(sold, 4, "tickets for 4 seats");
        }
    }
}
