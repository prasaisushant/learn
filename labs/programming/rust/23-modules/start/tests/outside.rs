/*
use cafe::{Shortage, Stock, report, total};

#[test]
fn the_entrance_offers_what_is_needed() {
    let mut stock = Stock::new("market", 500);
    assert_eq!(stock.take(200), Ok(()));
    assert_eq!(stock.take(400), Err(Shortage { missing: 100 }));
    assert!(report(&[stock]).contains("300 g"));
    assert_eq!(total(1, 1), 10);
}
*/
