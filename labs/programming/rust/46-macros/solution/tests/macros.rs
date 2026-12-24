use macros::{Builder, ensure, hashmap, states};
use std::cell::Cell;

#[test]
fn a_map() {
    let menu = hashmap! { "Tea" => 280, "Latte" => 300 + 80, };
    assert_eq!((menu.len(), menu["Latte"]), (2, 380));
    let empty: std::collections::HashMap<u8, u8> = hashmap! {};
    assert!(empty.is_empty());
}

fn order(cups: u32) -> Result<u32, Box<dyn std::error::Error>> {
    ensure!(cups > 0, "without cups, there is no order");
    ensure!(cups <= 20, "{cups} cups are too many, at most {}", 20);
    Ok(cups * 380)
}

#[test]
fn conditions() {
    assert_eq!(order(2).unwrap(), 760);
    assert_eq!(
        order(0).unwrap_err().to_string(),
        "without cups, there is no order"
    );
    assert_eq!(
        order(21).unwrap_err().to_string(),
        "21 cups are too many, at most 20"
    );
}

#[test]
fn the_condition_is_evaluated_once() {
    let counter = Cell::new(0);
    let check = || -> Result<(), String> {
        ensure!(counter.replace(counter.get() + 1) == 0, "no");
        Ok(())
    };
    assert_eq!(check(), Ok(()));
    assert_eq!(counter.get(), 1);
}

states! {
    pub enum State {
        Open = "open",
        InTheKitchen = "in the kitchen",
        Paid = "paid",
    }
}

#[test]
fn an_enum_with_names() {
    assert_eq!(State::ALL, [State::Open, State::InTheKitchen, State::Paid]);
    for state in State::ALL {
        assert_eq!(state.name().parse(), Ok(*state));
    }
    assert_eq!("burnt".parse::<State>(), Err("unknown: burnt".to_string()));
}

#[derive(Debug, PartialEq, Builder)]
struct Order {
    customer: String,
    cups: u32,
    notes: Vec<String>,
}

#[test]
fn a_builder() {
    let order = Order::builder()
        .cups(2_u32)
        .customer("Ada")
        .notes(["hot".to_string()])
        .build();
    let right = Order {
        customer: "Ada".into(),
        cups: 2,
        notes: vec!["hot".into()],
    };
    assert_eq!(order, Ok(right));
    assert_eq!(
        Order::builder().customer("Ada").build(),
        Err("the field `cups` is missing")
    );
}
