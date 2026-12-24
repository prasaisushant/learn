//! The clock of the board counts hundredths of a second in 16 bits. After 65,535 comes 0 again.
#![no_std]
#![forbid(unsafe_code)]

/// How much time lies between two readings of the clock (less than one full round).
pub const fn elapsed(start: u16, now: u16) -> u16 {
    // The difference is right across the overflow, too.
    now.wrapping_sub(start)
}

#[cfg(test)]
mod tests {
    use super::elapsed;

    #[test]
    fn ordinary() {
        assert_eq!(elapsed(100, 350), 250);
        assert_eq!(elapsed(7, 7), 0);
    }

    #[test]
    fn across_the_overflow() {
        // Started 0.36 seconds before the overflow, ended 2 seconds after it.
        assert_eq!(elapsed(65_500, 200), 236);
    }
}
