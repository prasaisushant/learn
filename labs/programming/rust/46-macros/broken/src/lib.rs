//! Macros for the store.

/// Prints how many there are, and gives the number back.
#[macro_export]
macro_rules! measure {
    ($name:literal, $value:expr) => {{
        ::std::println!("{}: {}", $name, $value);
        $value
    }};
}

/// The largest of several numbers.
#[macro_export]
macro_rules! largest {
    ($($number:expr),* $(,)?) => {{
        let mut largest = 0;
        $(
            if $number > largest {
                largest = $number;
            }
        )*
        largest
    }};
}
