#[derive(Default)]
pub struct IdMaker {}

impl IdMaker {
    pub fn next(&self) -> u64 {
        todo!("a new number")
    }
}

pub struct Limiter {}

impl Limiter {
    pub fn new(per_second: u32) -> Self {
        todo!("{per_second} calls per second")
    }

    pub fn allow(&self, second: u32) -> bool {
        todo!("is there room left in second {second}?")
    }
}

#[derive(Default)]
pub struct Winner {}

impl Winner {
    pub fn try_win(&self) -> bool {
        todo!("true for exactly one")
    }

    pub fn publish(&self, value: u32) {
        todo!("announce {value}")
    }

    pub fn value(&self) -> Option<u32> {
        todo!("the announced value")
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
