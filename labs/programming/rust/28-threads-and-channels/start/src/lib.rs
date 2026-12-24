use std::thread;
use std::time::Duration;

/// Takes 20 milliseconds, like every nozzle.
pub fn brew(drink: &str) -> String {
    thread::sleep(Duration::from_millis(20));
    format!("hot {drink}")
}

/// A price service that can be asked once.
pub type Source = Box<dyn FnOnce() -> u32 + Send>;

pub fn best_day(days: &[u32], value: impl Fn(&u32) -> u32 + Sync) -> Option<usize> {
    let _ = days.iter().map(value);
    todo!("a scope with several threads")
}

pub fn brew_all(orders: Vec<(u32, String)>, nozzles: usize) -> Vec<(u32, String)> {
    todo!("{} orders for {nozzles} nozzles", orders.len())
}

pub fn first_answer(sources: Vec<Source>, limit: Duration) -> Option<u32> {
    todo!("ask {} sources, wait {limit:?}", sources.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Instant;

    #[test]
    fn finds_the_best_day() {
        let days: Vec<u32> = (0..40).collect();
        let slow = |day: &u32| {
            thread::sleep(Duration::from_millis(10));
            (day * 7) % 41
        };
        let start = Instant::now();
        assert_eq!(best_day(&days, slow), Some(35));
        assert!(start.elapsed() < Duration::from_millis(300), "too slow");
        assert_eq!(best_day(&[], slow), None);
        assert_eq!(best_day(&[5, 5, 5], |d| *d), Some(0));
    }

    #[test]
    fn brews_with_all_nozzles() {
        let orders: Vec<_> = (0..20).map(|n| (n, format!("drink {n}"))).collect();
        let start = Instant::now();
        let cups = brew_all(orders, 4);
        assert!(start.elapsed() < Duration::from_millis(300), "too slow");
        assert_eq!(cups.len(), 20);
        for (i, (number, cup)) in cups.iter().enumerate() {
            assert_eq!(*number, i as u32);
            assert_eq!(*cup, format!("hot drink {i}"));
        }
    }

    #[test]
    fn takes_the_quickest() {
        fn source(ms: u64, price: u32) -> Source {
            Box::new(move || {
                thread::sleep(Duration::from_millis(ms));
                price
            })
        }
        let start = Instant::now();
        let limit = Duration::from_millis(200);
        let sources = vec![source(2_000, 1), source(30, 2), source(1_000, 3)];
        assert_eq!(first_answer(sources, limit), Some(2));
        assert_eq!(first_answer(vec![source(2_000, 1)], limit), None);
        assert_eq!(first_answer(vec![], limit), None);
        assert!(
            start.elapsed() < Duration::from_millis(900),
            "waited for the slow ones"
        );
    }
}
