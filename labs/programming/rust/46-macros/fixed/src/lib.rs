//! Macros for the store.

/// Prints how many there are, and gives the number back.
#[macro_export]
macro_rules! measure {
    ($name:literal, $value:expr) => {{
        // Evaluate it once. Who calls the macro sees only one call.
        let value = $value;
        ::std::println!("{}: {}", $name, value);
        value
    }};
}

/// The largest of several numbers.
#[macro_export]
macro_rules! largest {
    ($($number:expr),+ $(,)?) => {{
        let numbers = [$($number),+];
        let mut largest = numbers[0];
        for number in numbers {
            if number > largest {
                largest = number;
            }
        }
        largest
    }};
}
