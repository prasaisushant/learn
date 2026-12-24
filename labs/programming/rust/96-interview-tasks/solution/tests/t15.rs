use std::time::{Duration, Instant};
use tasks::t15::guests_per_drink;

#[test]
fn counts_different_guests() {
    let orders =
        [(1, "tea"), (1, "tea"), (2, "tea"), (2, "latte")].map(|(g, d)| (g, d.to_string()));
    assert_eq!(guests_per_drink(&orders), [("latte".to_string(), 1), ("tea".to_string(), 2)]);
    assert!(guests_per_drink(&[]).is_empty());
}

#[test]
fn two_hundred_thousand_orders() {
    let orders: Vec<(u32, String)> = (0..200_000u32)
        .map(|i| (i.wrapping_mul(7919) % 50_000, format!("drink {}", i % 5)))
        .collect();
    let start = Instant::now();
    let result = guests_per_drink(&orders);
    let time = start.elapsed();
    assert_eq!(result.len(), 5);
    assert!(time < Duration::from_millis(500), "{time:?}");
}
