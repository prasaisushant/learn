//! Controls the heating of the café.
//!
//! While offline, there is no `set`. This example must not compile:
//!
//! ```compile_fail
//! use heating::{Heating, Lock, Mode};
//! let mut heating = Heating::new();
//! heating.set(5.try_into().unwrap(), 21.try_into().unwrap(), Mode::Eco, Lock::Free);
//! ```
//!
//! The same with `connect()` compiles, so the reason is really the missing connection:
//!
//! ```
//! use heating::{Heating, Lock, Mode};
//! let mut heating = Heating::new().connect();
//! heating.set(5.try_into().unwrap(), 21.try_into().unwrap(), Mode::Eco, Lock::Free);
//! ```

use std::marker::PhantomData;

/// The number was not in the allowed range.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OutOfRange(pub u32);

/// A room, from 1 to 12.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Room(u32);

impl TryFrom<u32> for Room {
    type Error = OutOfRange;

    fn try_from(number: u32) -> Result<Self, OutOfRange> {
        match number {
            1..=12 => Ok(Self(number)),
            _ => Err(OutOfRange(number)),
        }
    }
}

/// A temperature, from 5 to 30 degrees.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Degrees(u32);

impl TryFrom<u32> for Degrees {
    type Error = OutOfRange;

    fn try_from(number: u32) -> Result<Self, OutOfRange> {
        match number {
            5..=30 => Ok(Self(number)),
            _ => Err(OutOfRange(number)),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    Eco,
    Comfort,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Lock {
    Locked,
    Free,
}

/// State: no connection yet.
pub struct Offline;
/// State: connected.
pub struct Online;

pub struct Heating<State> {
    log: Vec<String>,
    state: PhantomData<State>,
}

impl Heating<Offline> {
    #[expect(clippy::new_without_default, reason = "`new().connect()` reads better")]
    pub fn new() -> Self {
        Self {
            log: Vec::new(),
            state: PhantomData,
        }
    }

    #[must_use = "gives back the connected heating"]
    pub fn connect(self) -> Heating<Online> {
        Heating {
            log: self.log,
            state: PhantomData,
        }
    }
}

impl Heating<Online> {
    pub fn set(&mut self, room: Room, degrees: Degrees, mode: Mode, lock: Lock) {
        self.log.push(format!(
            "room {}: {} degrees, {mode:?}, {lock:?}",
            room.0, degrees.0
        ));
    }
}

impl<State> Heating<State> {
    pub fn log(&self) -> &[String] {
        &self.log
    }
}
