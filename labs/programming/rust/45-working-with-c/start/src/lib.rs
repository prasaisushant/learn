//! Safe access to the price list by "R.".
#![allow(unused_variables, dead_code)] // TODO: remove this line at the end
#![deny(clippy::undocumented_unsafe_blocks)]

/// The declarations, made from `old/prices.h`.
pub mod sys {
    #![allow(non_camel_case_types, clippy::all)]
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

use std::ptr::NonNull;

#[derive(Debug, PartialEq, thiserror::Error)]
pub enum PriceError {
    #[error("the list is full")]
    Full,
    #[error("this drink is already in the list")]
    Duplicate,
    #[error("the name contains a zero byte")]
    BadName,
    #[error("unknown code {0}")]
    Other(i32),
}

/// Invariant: `list` comes from `prices_open` and was not closed yet.
pub struct PriceList {
    list: NonNull<sys::prices>,
}

impl PriceList {
    /// # Panics
    /// If there is no memory left.
    pub fn new() -> Self {
        todo!()
    }

    pub fn add(&mut self, name: &str, cents: u32) -> Result<(), PriceError> {
        todo!()
    }

    pub fn price(&self, name: &str) -> Option<u32> {
        todo!()
    }

    pub fn len(&self) -> usize {
        todo!()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// The name at the place `index`, in capital letters.
    pub fn name(&self, index: usize) -> Option<String> {
        todo!()
    }

    /// # Panics
    /// If there is no memory left.
    pub fn summary(&self) -> String {
        todo!()
    }

    /// Calls `visit` with the name and the price of each drink.
    pub fn for_each<F: FnMut(&str, u32)>(&self, visit: F) {
        todo!()
    }
}

impl Default for PriceList {
    fn default() -> Self {
        Self::new()
    }
}

impl Drop for PriceList {
    fn drop(&mut self) {
        // TODO
    }
}
