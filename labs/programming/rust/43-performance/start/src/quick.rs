//! The quick version. It must give exactly the same result as `slow.rs`.

use crate::{Top, slow};

pub fn top_customers(text: &str, count: usize) -> Vec<Top> {
    // TODO: your version. This one is at least correct.
    slow::top_customers(text, count)
}
