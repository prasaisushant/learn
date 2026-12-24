use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};

#[derive(Default)]
pub struct IdMaker {
    last: AtomicU64,
}

impl IdMaker {
    pub fn next(&self) -> u64 {
        // Relaxed: only the number itself matters, no other data hangs on it.
        self.last.fetch_add(1, Ordering::Relaxed) + 1
    }
}

pub struct Limiter {
    per_second: u32,
    /// Upper 32 bits: the second. Lower 32 bits: how many calls were allowed in it.
    state: AtomicU64,
}

impl Limiter {
    pub fn new(per_second: u32) -> Self {
        Self {
            per_second,
            state: AtomicU64::new(0),
        }
    }

    pub fn allow(&self, second: u32) -> bool {
        let next = |state: u64| {
            let (last, count) = ((state >> 32) as u32, state as u32);
            // Somebody with a slightly older second counts for the newest one.
            let (now, count) = if second > last {
                (second, 0)
            } else {
                (last, count)
            };
            (count < self.per_second).then(|| (u64::from(now) << 32) | u64::from(count + 1))
        };
        // Relaxed: everything that must fit together is in this one number.
        self.state
            .try_update(Ordering::Relaxed, Ordering::Relaxed, next)
            .is_ok()
    }
}

#[derive(Default)]
pub struct Winner {
    taken: AtomicBool,
    value: AtomicU32,
    ready: AtomicBool,
}

impl Winner {
    pub fn try_win(&self) -> bool {
        // Relaxed: it only decides who wins. The data goes over `ready`.
        !self.taken.swap(true, Ordering::Relaxed)
    }

    pub fn publish(&self, value: u32) {
        // Relaxed: the line below makes it visible.
        self.value.store(value, Ordering::Relaxed);
        // Release: whoever sees the flag also sees the value above.
        self.ready.store(true, Ordering::Release);
    }

    pub fn value(&self) -> Option<u32> {
        // Acquire: the partner of the Release in `publish`.
        let ready = self.ready.load(Ordering::Acquire);
        ready.then(|| self.value.load(Ordering::Relaxed))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashSet;
    use std::thread;

    /// Runs the task in 8 threads and collects the results.
    fn eight<T: Send>(task: impl Fn(u32) -> T + Sync) -> Vec<T> {
        let task = &task;
        thread::scope(|s| {
            let all: Vec<_> = (0..8).map(|n| s.spawn(move || task(n))).collect();
            all.into_iter().map(|w| w.join().unwrap()).collect()
        })
    }

    #[test]
    fn no_number_twice() {
        let ids = IdMaker::default();
        let all = eight(|_| (0..10_000).map(|_| ids.next()).collect::<Vec<_>>());
        let different: HashSet<u64> = all.into_iter().flatten().collect();
        assert_eq!(different.len(), 80_000);
        assert_eq!(different.iter().max(), Some(&80_000));
    }

    #[test]
    fn limits_each_second() {
        let limiter = Limiter::new(3);
        let second: Vec<_> = (0..5).map(|_| limiter.allow(7)).collect();
        assert_eq!(second, [true, true, true, false, false]);
        assert!(limiter.allow(8));
        assert!(!Limiter::new(0).allow(1));
    }

    #[test]
    fn limits_with_many_threads() {
        let limiter = Limiter::new(100);
        for second in 1..200 {
            let allowed = eight(|_| (0..50).filter(|_| limiter.allow(second)).count());
            assert_eq!(allowed.iter().sum::<usize>(), 100, "in second {second}");
        }
    }

    #[test]
    fn exactly_one_wins() {
        for _ in 0..200 {
            let winner = Winner::default();
            assert_eq!(winner.value(), None);
            let won = eight(|n| {
                let won = winner.try_win();
                if won {
                    winner.publish(n + 100);
                }
                let seen = winner.value();
                assert!(seen.is_none_or(|v| v >= 100), "flag seen, but no value");
                won
            });
            assert_eq!(won.iter().filter(|w| **w).count(), 1);
            let n = won.iter().position(|w| *w).unwrap();
            assert_eq!(winner.value(), Some(n as u32 + 100));
        }
    }
}
