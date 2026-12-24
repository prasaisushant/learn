use std::time::{Duration, Instant};
use storm::breaker::Breaker;
use storm::budget::Budget;
use storm::order::{FirstOrder, Item, Order, read, write};

#[test]
fn some_repetitions_are_allowed_at_once() {
    let mut budget = Budget::default();
    let allowed = (0..100).filter(|_| budget.may_repeat()).count();
    assert_eq!(allowed, 10);
}

#[test]
fn only_a_tenth_may_be_repeated_in_the_long_run() {
    let mut budget = Budget::default();
    let mut repeated = 0;
    for _ in 0..10_000 {
        budget.first_attempt();
        repeated += usize::from(budget.may_repeat());
    }
    assert!((1_000..=1_011).contains(&repeated), "{repeated} repetitions for 10000 requests");
}

#[test]
fn quiet_days_do_not_save_up_a_storm() {
    let mut budget = Budget::default();
    for _ in 0..1_000_000 {
        budget.first_attempt();
    }
    let allowed = (0..100).filter(|_| budget.may_repeat()).count();
    assert_eq!(allowed, 10);
}

/// Five failures in a row, so that it has just interrupted.
fn interrupted(now: Instant) -> Breaker {
    let mut breaker = Breaker::default();
    for _ in 0..5 {
        assert!(breaker.allows(now));
        breaker.report(now, false);
    }
    breaker
}

const SECOND: Duration = Duration::from_secs(1);

#[test]
fn five_failures_in_a_row_interrupt() {
    let now = Instant::now();
    let mut breaker = interrupted(now);
    assert!(!breaker.allows(now));
    assert!(!breaker.allows(now + 4 * SECOND));
}

#[test]
fn a_success_in_between_counts() {
    let now = Instant::now();
    let mut breaker = Breaker::default();
    for _ in 0..10 {
        for ok in [false, false, false, false, true] {
            breaker.report(now, ok);
        }
    }
    assert!(breaker.allows(now));
}

#[test]
fn after_the_pause_only_one_goes_to_look() {
    let now = Instant::now();
    let mut breaker = interrupted(now);
    let later = now + 5 * SECOND;
    assert!(breaker.allows(later));
    assert!(!breaker.allows(later), "the second one must wait for the first");
    breaker.report(later, true);
    assert!(breaker.allows(later) && breaker.allows(later));
}

#[test]
fn if_the_one_fails_the_pause_begins_again() {
    let now = Instant::now();
    let mut breaker = interrupted(now);
    let later = now + 5 * SECOND;
    assert!(breaker.allows(later));
    breaker.report(later, false);
    assert!(!breaker.allows(later + 4 * SECOND));
    assert!(breaker.allows(later + 5 * SECOND));
}

#[test]
fn if_the_one_never_comes_back_another_one_goes() {
    let now = Instant::now();
    let mut breaker = interrupted(now);
    assert!(breaker.allows(now + 5 * SECOND));
    assert!(breaker.allows(now + 10 * SECOND));
}

#[test]
fn a_latecomer_changes_nothing() {
    let now = Instant::now();
    let mut breaker = interrupted(now);
    breaker.report(now + SECOND, true);
    assert!(!breaker.allows(now + SECOND));
}

fn breakfast() -> Order {
    let item = |drink: &str, cents| Item { drink: drink.into(), cents };
    Order { items: vec![item("latte", 350), item("croissant", 220)] }
}

#[test]
fn the_oldest_orders_are_still_readable() {
    // 1.15 * 100.0 is 114.99999999999999
    let order = read(r#"{"drink":"espresso","price":1.15}"#).unwrap();
    assert_eq!(order, Order { items: vec![Item { drink: "espresso".into(), cents: 115 }] });
}

#[test]
fn both_programs_can_read_during_the_change() {
    let text = write(&breakfast(), true).unwrap();
    assert_eq!(read(&text).unwrap(), breakfast());
    let old: FirstOrder = serde_json::from_str(&text).unwrap();
    assert_eq!(old, FirstOrder { drink: "latte + croissant".into(), price: 5.7 });
}

#[test]
fn afterwards_the_old_fields_are_gone() {
    let text = write(&breakfast(), false).unwrap();
    assert!(!text.contains("price"), "{text}");
    assert_eq!(read(&text).unwrap(), breakfast());
}
