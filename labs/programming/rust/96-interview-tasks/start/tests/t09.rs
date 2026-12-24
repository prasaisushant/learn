use std::time::{Duration, Instant};
use tasks::t09::Limiter;

const MS: Duration = Duration::from_millis(1);

#[test]
fn first_a_burst_then_steadily() {
    let start = Instant::now();
    let mut limiter = Limiter::new(10, 3, start);
    let passed = (0..1000).filter(|&ms| limiter.check(start + ms * MS).is_ok()).count();
    assert!((12..=13).contains(&passed), "{passed}");
}

#[test]
fn it_says_when_to_come_back() {
    let start = Instant::now();
    let mut limiter = Limiter::new(10, 1, start);
    assert!(limiter.check(start).is_ok());
    let wait = limiter.check(start).unwrap_err();
    assert!(wait > 99 * MS && wait < 101 * MS, "{wait:?}");
    assert!(limiter.check(start + wait + MS).is_ok());
}

#[test]
fn a_quiet_night_does_not_save_up() {
    let start = Instant::now();
    let mut limiter = Limiter::new(10, 3, start);
    let morning = start + Duration::from_secs(36_000);
    assert_eq!((0..100).filter(|_| limiter.check(morning).is_ok()).count(), 3);
}

#[test]
fn time_that_runs_backwards_gives_nothing() {
    let start = Instant::now() + Duration::from_secs(10);
    let mut limiter = Limiter::new(10, 1, start);
    assert!(limiter.check(start).is_ok());
    assert!(limiter.check(start - Duration::from_secs(5)).is_err());
    assert!(limiter.check(start).is_err());
}
