use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
pub struct Line {
    pub count: u32,
    pub drink: String,
}

#[derive(Debug, PartialEq)]
pub enum OrderError {
    Empty,
    BadCount(String),
    NoDrink,
}

impl fmt::Display for OrderError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            OrderError::Empty => write!(f, "the order is empty"),
            OrderError::BadCount(text) => write!(f, "{text:?} is not a number from 1 to 99"),
            OrderError::NoDrink => write!(f, "after the number, the drink is missing"),
        }
    }
}

impl std::error::Error for OrderError {}

/// "2x flat white" or "tea". Without a number, it is one.
/// A number is there if the first word begins with a digit.
impl FromStr for Line {
    type Err = OrderError;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let text = text.trim();
        if text.is_empty() {
            return Err(OrderError::Empty);
        }
        if !text.starts_with(|c: char| c.is_ascii_digit()) {
            return Ok(Line { count: 1, drink: text.to_string() });
        }
        let (number, drink) = text.split_once(' ').unwrap_or((text, ""));
        let count = number
            .strip_suffix('x')
            .and_then(|n| n.parse().ok())
            .filter(|n| (1..=99).contains(n))
            .ok_or_else(|| OrderError::BadCount(number.to_string()))?;
        match drink.trim() {
            "" => Err(OrderError::NoDrink),
            drink => Ok(Line { count, drink: drink.to_string() }),
        }
    }
}

/// All lines of an order, separated by commas. The first fault ends it.
pub fn order(text: &str) -> Result<Vec<Line>, OrderError> {
    text.split(',').map(str::parse).collect()
}
