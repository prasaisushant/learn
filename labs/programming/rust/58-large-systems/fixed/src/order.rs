use serde::{Deserialize, Serialize};

/// An order as we think of it today: several items, and money in cents.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Order {
    pub items: Vec<Item>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Item {
    pub drink: String,
    pub cents: u32,
}

/// How it was in the beginning: one drink, and the price as a decimal number.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FirstOrder {
    pub drink: String,
    pub price: f64,
}

/// Everything that may still be lying around somewhere. The new form is tried first.
#[derive(Deserialize)]
#[serde(untagged)]
enum Stored {
    Now(Order),
    First(FirstOrder),
}

impl From<Stored> for Order {
    fn from(stored: Stored) -> Self {
        match stored {
            Stored::Now(order) => order,
            Stored::First(old) => {
                let cents = (old.price * 100.0).round() as u32;
                Order { items: vec![Item { drink: old.drink, cents }] }
            }
        }
    }
}

/// Reads all forms that have ever existed.
pub fn read(json: &str) -> serde_json::Result<Order> {
    serde_json::from_str::<Stored>(json).map(Order::from)
}

/// Both forms in one text. Each side takes the fields that it knows.
#[derive(Serialize)]
struct Both<'a> {
    #[serde(flatten)]
    now: &'a Order,
    #[serde(flatten)]
    first: Option<FirstOrder>,
}

/// As long as old programs are still reading, the old fields are written as well.
pub fn write(order: &Order, old_readers: bool) -> serde_json::Result<String> {
    let first = old_readers.then(|| FirstOrder {
        drink: order.items.iter().map(|i| i.drink.as_str()).collect::<Vec<_>>().join(" + "),
        price: f64::from(order.items.iter().map(|i| i.cents).sum::<u32>()) / 100.0,
    });
    serde_json::to_string(&Both { now: order, first })
}
