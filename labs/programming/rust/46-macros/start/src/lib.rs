//! Three macros by example, and a derive macro.

pub use builder_derive::Builder;

/// Makes a `HashMap`: `hashmap! { "Tea" => 280, "Latte" => 380 }`.
#[macro_export]
macro_rules! hashmap {
    () => {
        ::std::collections::HashMap::new() // TODO: more than an empty one
    };
}

/// Leaves the function with an error if the condition is not met:
/// `ensure!(cups > 0, "{cups} cups are not enough")`.
#[macro_export]
macro_rules! ensure {
    ($condition:expr, $message:literal) => {
        // TODO
    };
}

/// An enum with a name in text for each variant:
/// `states! { pub enum State { Open = "open", Paid = "paid" } }`.
/// It gets `ALL`, `name()` and `FromStr`. The error of `FromStr` is a `String`.
#[macro_export]
macro_rules! states {
    ($vis:vis enum $name:ident { $($variant:ident),+ }) => {
        // TODO
    };
}
