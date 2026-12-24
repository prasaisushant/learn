//! Three partners, three formats, one type inside.

use serde::Deserialize;

/// What our own program works with.
#[derive(Debug, Clone, PartialEq, Deserialize)]
#[serde(try_from = "WebOrder")]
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

/// 19.99 becomes 1999. Nothing negative, nothing absurd.
fn to_cents(euros: f64) -> Result<u32, String> {
    let cents = euros * 100.0;
    if (0.0..=1_000_000.0).contains(&cents) {
        Ok(cents as u32)
    } else {
        Err(format!("{euros} is no price"))
    }
}

// ---- Partner 1: the website, one JSON object ----

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct WebOrder {
    customer_name: String,
    #[serde(rename = "type")]
    drink: String,
    #[serde(default = "one")]
    cup_count: u8,
    price: f64,
}

fn one() -> u8 {
    1
}

impl TryFrom<WebOrder> for Order {
    type Error = String;
    fn try_from(web: WebOrder) -> Result<Self, String> {
        Order::new(
            &web.customer_name,
            &web.drink,
            web.cup_count,
            to_cents(web.price)?,
        )
    }
}

pub fn from_web(json: &str) -> Result<Order, String> {
    serde_json::from_str(json).map_err(|e| e.to_string())
}

// ---- Partner 2: the app, one event per line ----

#[derive(Deserialize)]
#[serde(tag = "event", rename_all = "snake_case")]
enum Event {
    Ordered {
        customer: String,
        drink: String,
        cups: u8,
        cents: u32,
    },
    Cancelled {
        customer: String,
    },
    #[serde(other)]
    Unknown,
}

/// Orders that have not been cancelled again.
pub fn from_app(lines: &str) -> Result<Vec<Order>, String> {
    let mut orders: Vec<Order> = Vec::new();
    for (number, line) in lines.lines().enumerate() {
        let place = |e: String| format!("line {}: {e}", number + 1);
        match serde_json::from_str(line).map_err(|e| place(e.to_string()))? {
            Event::Ordered {
                customer,
                drink,
                cups,
                cents,
            } => {
                orders.push(Order::new(&customer, &drink, cups, cents).map_err(place)?);
            }
            Event::Cancelled { customer } => orders.retain(|o| o.customer != customer),
            Event::Unknown => {}
        }
    }
    Ok(orders)
}

// ---- Partner 3: the hotel, a table ----

#[derive(Deserialize)]
struct Row {
    #[serde(rename = "Guest")]
    customer: String,
    #[serde(rename = "Drink")]
    drink: String,
    #[serde(rename = "Cups")]
    cups: u8,
    #[serde(rename = "Cents")]
    cents: u32,
}

/// The good orders, and the messages about the bad ones.
pub fn from_hotel(table: &str) -> (Vec<Order>, Vec<String>) {
    let (mut orders, mut problems) = (Vec::new(), Vec::new());
    for row in csv::Reader::from_reader(table.as_bytes()).deserialize::<Row>() {
        let order = row
            .map_err(|e| e.to_string())
            .and_then(|r| Order::new(&r.customer, &r.drink, r.cups, r.cents));
        match order {
            Ok(order) => orders.push(order),
            Err(problem) => problems.push(problem),
        }
    }
    (orders, problems)
}
