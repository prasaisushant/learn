//! Safe access to the price list by "R.".
#![deny(clippy::undocumented_unsafe_blocks)]

/// The declarations, made from `old/prices.h`.
pub mod sys {
    #![allow(non_camel_case_types, clippy::all)]
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

use std::ffi::{CStr, CString, c_char, c_void};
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
        // SAFETY: `prices_open` has no conditions.
        let list = unsafe { sys::prices_open() };
        PriceList {
            list: NonNull::new(list).expect("no memory for the price list"),
        }
    }

    pub fn add(&mut self, name: &str, cents: u32) -> Result<(), PriceError> {
        let name = CString::new(name).map_err(|_| PriceError::BadName)?;
        // SAFETY: the list is open (invariant). `name` is a C string, and the list copies it.
        match unsafe { sys::prices_add(self.list.as_ptr(), name.as_ptr(), cents) } {
            0 => Ok(()),
            sys::PRICES_FULL => Err(PriceError::Full),
            sys::PRICES_DUPLICATE => Err(PriceError::Duplicate),
            other => Err(PriceError::Other(other)),
        }
    }

    pub fn price(&self, name: &str) -> Option<u32> {
        // A name with a zero byte can't be in the list.
        let name = CString::new(name).ok()?;
        let mut cents = 0;
        // SAFETY: the list is open, `name` is a C string, `cents` a valid place for a `u32`.
        let code = unsafe { sys::prices_get(self.list.as_ptr(), name.as_ptr(), &mut cents) };
        (code == 0).then_some(cents)
    }

    pub fn len(&self) -> usize {
        // SAFETY: the list is open.
        unsafe { sys::prices_count(self.list.as_ptr()) }
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// The name at the place `index`, in capital letters.
    pub fn name(&self, index: usize) -> Option<String> {
        // SAFETY: the list is open. Any index is allowed.
        let text = unsafe { sys::prices_name(self.list.as_ptr(), index) };
        if text.is_null() {
            return None;
        }
        // SAFETY: not null, and a C string. It is valid only until the next call, so we copy it.
        let text = unsafe { CStr::from_ptr(text) };
        Some(text.to_string_lossy().into_owned())
    }

    /// # Panics
    /// If there is no memory left.
    pub fn summary(&self) -> String {
        // SAFETY: the list is open.
        let text = unsafe { sys::prices_summary(self.list.as_ptr()) };
        assert!(!text.is_null(), "no memory for the summary");
        // SAFETY: not null, and a C string. It belongs to us until we free it.
        let copy = unsafe { CStr::from_ptr(text) }
            .to_string_lossy()
            .into_owned();
        // SAFETY: it comes from `prices_summary`, and nobody uses it any more.
        unsafe { sys::prices_free_text(text) };
        copy
    }

    /// Calls `visit` with the name and the price of each drink.
    pub fn for_each<F: FnMut(&str, u32)>(&self, mut visit: F) {
        unsafe extern "C" fn window<F: FnMut(&str, u32)>(
            name: *const c_char,
            cents: u32,
            data: *mut c_void,
        ) {
            // SAFETY: `data` points to `visit` below. It lives until `prices_each` has finished.
            let visit = unsafe { &mut *data.cast::<F>() };
            // SAFETY: C passes on a C string that is valid during this call.
            let name = unsafe { CStr::from_ptr(name) };
            visit(&name.to_string_lossy(), cents);
        }
        // SAFETY: the list is open, and `window::<F>` fits to the type behind `data`.
        unsafe {
            sys::prices_each(
                self.list.as_ptr(),
                Some(window::<F>),
                (&raw mut visit).cast(),
            )
        };
    }
}

impl Default for PriceList {
    fn default() -> Self {
        Self::new()
    }
}

impl Drop for PriceList {
    fn drop(&mut self) {
        // SAFETY: the list is open, and `drop` runs only once.
        unsafe { sys::prices_close(self.list.as_ptr()) }
    }
}
