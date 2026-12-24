//! Three partners, three formats, one type inside.

/// What our own program works with.
#[derive(Debug, Clone, PartialEq)]
pub struct Order {
    pub customer: String,
    pub drink: String,
    /// 1 to 20
    pub cups: u8,
    pub cents: u32,
}

impl Order {
    /// The only way to an order. Checks what a type alone cannot.
    pub fn new(customer: &str, drink: &str, cups: u8, cents: u32) -> Result<Self, String> {
        if customer.trim().is_empty() {
            return Err("a customer needs a name".into());
        }
        if !(1..=20).contains(&cups) {
            return Err(format!("{cups} cups, but 1 to 20 are possible"));
        }
        Ok(Order {
            customer: customer.into(),
            drink: drink.into(),
            cups,
            cents,
        })
    }
}

/// Partner 1: the website, one JSON object.
pub fn from_web(json: &str) -> Result<Order, String> {
    todo!("read {json}")
}

/// Partner 2: the app, one event per line. Orders that have not been cancelled again.
pub fn from_app(lines: &str) -> Result<Vec<Order>, String> {
    todo!("read {lines}")
}

/// Partner 3: the hotel, a table. The good orders, and the messages about the bad ones.
pub fn from_hotel(table: &str) -> (Vec<Order>, Vec<String>) {
    todo!("read {table}")
}
