use tasks::t04::{Line, OrderError, order};

fn line(count: u32, drink: &str) -> Line {
    Line { count, drink: drink.into() }
}

#[test]
fn good_orders() {
    assert_eq!(order("2x flat white, tea").unwrap(), [line(2, "flat white"), line(1, "tea")]);
    assert_eq!(order("  99x  tea ").unwrap(), [line(99, "tea")]);
}

#[test]
fn bad_orders() {
    assert_eq!(order(""), Err(OrderError::Empty));
    assert_eq!(order("tea,,latte"), Err(OrderError::Empty));
    assert_eq!(order("0x tea"), Err(OrderError::BadCount("0x".into())));
    assert_eq!(order("100x tea"), Err(OrderError::BadCount("100x".into())));
    assert_eq!(order("3 tea"), Err(OrderError::BadCount("3".into())));
    assert_eq!(order("3x"), Err(OrderError::NoDrink));
}

#[test]
fn the_message_is_for_people() {
    let error: Box<dyn std::error::Error> = Box::new(order("0x tea").unwrap_err());
    assert_eq!(error.to_string(), "\"0x\" is not a number from 1 to 99");
}
