use std::io::{self, BufRead};

/// The n addresses with the most lines in the log, the largest first.
/// With the same number, the address decides, in the order of the alphabet.
/// The address is the first word of a line. Empty lines don't count.
pub fn top(log: impl BufRead, n: usize) -> io::Result<Vec<(String, u32)>> {
    todo!()
}
