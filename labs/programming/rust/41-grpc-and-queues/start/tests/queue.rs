use queue::{Queue, Settings};
use std::collections::HashMap;
use std::time::{Duration, Instant};

const SECOND: Duration = Duration::from_secs(1);

/// Lent for 30 seconds, 3 tries, pauses of 1 and 2 seconds.
fn queue(jobs: &[&str]) -> (Queue, Instant) {
    let mut queue = Queue::new(Settings {
        lease: 30 * SECOND,
        max_tries: 3,
        first_pause: SECOND,
    });
    for job in jobs {
        queue.put(job);
    }
    (queue, Instant::now())
}

#[test]
fn first_in_first_out() {
    let (mut q, now) = queue(&["a", "b"]);
    let a = q.take(now).unwrap();
    assert_eq!((a.job.as_str(), a.tries), ("a", 1));
    let b = q.take(now).unwrap();
    assert_eq!(b.job, "b");
    assert_eq!(q.take(now), None, "both are lent out");
    assert_eq!(q.len(), 2);
    assert!(q.ack(a.receipt, now));
    assert!(!q.ack(a.receipt, now), "only once");
    assert!(q.ack(b.receipt, now));
    assert!(q.is_empty());
}

#[test]
fn a_dead_worker_gives_nothing_back_but_the_time_does() {
    let (mut q, now) = queue(&["a"]);
    q.take(now).unwrap();
    assert_eq!(q.take(now + 29 * SECOND), None);
    let again = q.take(now + 31 * SECOND).unwrap();
    assert_eq!((again.job.as_str(), again.tries), ("a", 2));
}

#[test]
fn pauses_grow() {
    let (mut q, now) = queue(&["a", "b"]);
    let a = q.take(now).unwrap();
    assert!(q.nack(a.receipt, now));
    assert_eq!(q.take(now).unwrap().job, "b", "a must wait, b may go first");
    assert_eq!(q.take(now), None);
    let a = q.take(now + SECOND).unwrap();
    assert!(q.nack(a.receipt, now + SECOND));
    assert_eq!(q.take(now + 2 * SECOND), None, "now 2 seconds");
    assert_eq!(q.take(now + 3 * SECOND).unwrap().tries, 3);
}

#[test]
fn a_late_ack_does_not_count() {
    let (mut q, now) = queue(&["a"]);
    let slow = q.take(now).unwrap();
    let later = now + 40 * SECOND;
    let quick = q.take(later).unwrap();
    assert_ne!(slow.receipt, quick.receipt);
    assert!(
        !q.ack(slow.receipt, later),
        "too late, somebody else has it"
    );
    assert!(!q.nack(slow.receipt, later));
    assert_eq!(q.len(), 1, "the job must not disappear");
    assert!(q.ack(quick.receipt, later));
    assert!(q.is_empty());
}

#[test]
fn after_three_tries_it_goes_aside() {
    let (mut q, mut now) = queue(&["bad", "good"]);
    for _ in 0..3 {
        while let Some(lent) = q.take(now) {
            if lent.job == "good" {
                assert!(q.ack(lent.receipt, now));
            }
            // The worker with "bad" crashes, and says nothing.
        }
        now += 60 * SECOND;
    }
    assert_eq!(q.take(now), None);
    assert_eq!(q.dead(), ["bad"]);
    assert!(q.is_empty());
}

/// Workers crash, are slow, or say no, thousands of times. No job may get lost.
#[test]
fn nothing_gets_lost() {
    let mut random = fastrand::Rng::with_seed(7);
    for _ in 0..300 {
        let names: Vec<String> = (0..20).map(|n| n.to_string()).collect();
        let refs: Vec<&str> = names.iter().map(String::as_str).collect();
        let (mut q, mut now) = queue(&refs);
        let mut finished: HashMap<String, u32> = HashMap::new();
        let mut busy = Vec::new();
        while !q.is_empty() {
            now += Duration::from_millis(random.u64(0..5000));
            if let Some(lent) = q.take(now) {
                assert!(lent.tries <= 3);
                busy.push(lent);
            }
            if busy.is_empty() || random.bool() {
                continue;
            }
            let lent = busy.swap_remove(random.usize(..busy.len()));
            match random.u8(0..4) {
                0 => {} // the plug is pulled
                1 => _ = q.nack(lent.receipt, now),
                _ => {
                    if q.ack(lent.receipt, now) {
                        *finished.entry(lent.job).or_default() += 1;
                    }
                }
            }
        }
        for name in &names {
            let done = finished.get(name).copied().unwrap_or(0);
            let dead = q.dead().iter().filter(|d| *d == name).count() as u32;
            assert_eq!(
                done + dead,
                1,
                "job {name}: {done} times done, {dead} times dead"
            );
        }
    }
}
