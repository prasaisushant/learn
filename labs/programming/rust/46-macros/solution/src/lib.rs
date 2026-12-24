//! Three macros by example, and a derive macro.

pub use builder_derive::Builder;

/// Makes a `HashMap`: `hashmap! { "Tea" => 280, "Latte" => 380 }`.
#[macro_export]
macro_rules! hashmap {
    ($($key:expr => $value:expr),* $(,)?) => {
        ::std::collections::HashMap::from([$(($key, $value)),*])
    };
}

/// Leaves the function with an error if the condition is not met:
/// `ensure!(cups > 0, "{cups} cups are not enough")`.
#[macro_export]
macro_rules! ensure {
    ($condition:expr, $($message:tt)+) => {
        if !$condition {
            return ::std::result::Result::Err(::std::format!($($message)+).into());
        }
    };
}

/// An enum with a name in text for each variant:
/// `states! { pub enum State { Open = "open", Paid = "paid" } }`.
/// It gets `ALL`, `name()` and `FromStr`. The error of `FromStr` is a `String`.
#[macro_export]
macro_rules! states {
    ($vis:vis enum $name:ident { $($variant:ident = $text:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
        $vis enum $name { $($variant),+ }

        impl $name {
            $vis const ALL: &'static [$name] = &[$($name::$variant),+];

            $vis fn name(self) -> &'static str {
                match self {
                    $($name::$variant => $text),+
                }
            }
        }

        impl ::std::str::FromStr for $name {
            type Err = ::std::string::String;

            fn from_str(text: &str) -> ::std::result::Result<Self, Self::Err> {
                match text {
                    $($text => ::std::result::Result::Ok($name::$variant),)+
                    other => ::std::result::Result::Err(::std::format!("unknown: {other}")),
                }
            }
        }
    };
}
