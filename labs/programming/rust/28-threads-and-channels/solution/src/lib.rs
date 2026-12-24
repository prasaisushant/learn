use std::cmp::Reverse;
use std::sync::mpsc;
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
    const THREADS: usize = 4;
    let size = days.len().div_ceil(THREADS).max(1);
    let value = &value;
    // The best of a part. With equal values, `Reverse` prefers the smaller index.
    let best = |part: &[u32], first: usize| {
        let numbered = part.iter().enumerate();
        numbered
            .map(|(i, day)| (value(day), Reverse(first + i)))
            .max()
    };
    thread::scope(|s| {
        let workers: Vec<_> = days
            .chunks(size)
            .enumerate()
            .map(|(n, part)| s.spawn(move || best(part, n * size)))
            .collect();
        let bests = workers.into_iter().filter_map(|w| w.join().unwrap());
        bests.max().map(|(_, Reverse(index))| index)
    })
}

pub fn brew_all(orders: Vec<(u32, String)>, nozzles: usize) -> Vec<(u32, String)> {
    let (ready, cups) = mpsc::channel();
    thread::scope(|s| {
        let mut queues = Vec::new();
        for _ in 0..nozzles.max(1) {
            let (sender, queue) = mpsc::sync_channel::<(u32, String)>(1);
            let ready = ready.clone();
            s.spawn(move || {
                for (number, drink) in queue {
                    ready.send((number, brew(&drink))).expect("main receives");
                }
            });
            queues.push(sender);
        }
        drop(ready);
        for (order, queue) in orders.into_iter().zip(queues.iter().cycle()) {
            queue.send(order).expect("the nozzle works");
        }
        drop(queues); // Now the nozzles know that nothing more is coming.

        let mut all: Vec<_> = cups.iter().collect();
        all.sort();
        all
    })
}

pub fn first_answer(sources: Vec<Source>, limit: Duration) -> Option<u32> {
    let (sender, answers) = mpsc::channel();
    for source in sources {
        let sender = sender.clone();
        // When the answer comes too late, nobody receives any more. That is all right.
        thread::spawn(move || sender.send(source()).ok());
    }
    drop(sender);
    answers.recv_timeout(limit).ok()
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
