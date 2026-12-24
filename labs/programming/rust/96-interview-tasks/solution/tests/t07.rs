use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};
use std::thread;
use std::time::{Duration, Instant};
use tasks::t07::parallel_map;

#[test]
fn keeps_the_order() {
    let items: Vec<u64> = (0..1000).collect();
    let want: Vec<u64> = items.iter().map(|n| n * n).collect();
    assert_eq!(parallel_map(&items, 4, |n| n * n), want);
    assert!(parallel_map(&[], 4, |n: &u64| *n).is_empty());
    assert_eq!(parallel_map(&[1], 0, |n| n + 1), [2]);
}

#[test]
fn one_slow_item_does_not_hold_up_the_others() {
    let mut pauses = vec![5; 40];
    pauses[0] = 100;
    let start = Instant::now();
    parallel_map(&pauses, 4, |ms| thread::sleep(Duration::from_millis(*ms)));
    assert!(start.elapsed() < Duration::from_millis(160), "{:?}", start.elapsed());
}

#[test]
fn never_more_threads_than_allowed() {
    let (now, most) = (AtomicUsize::new(0), AtomicUsize::new(0));
    parallel_map(&[(); 50], 3, |_| {
        most.fetch_max(now.fetch_add(1, SeqCst) + 1, SeqCst);
        thread::sleep(Duration::from_millis(1));
        now.fetch_sub(1, SeqCst);
    });
    assert!(most.load(SeqCst) <= 3);
}
