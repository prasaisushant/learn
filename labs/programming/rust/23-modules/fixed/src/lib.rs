//! Prices, stock and reports of the café.

mod price;
mod report;
mod stock;

pub use price::total;
pub use report::report;
pub use stock::{Shortage, Stock};
