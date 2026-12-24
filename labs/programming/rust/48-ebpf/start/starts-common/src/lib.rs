#![no_std]

/// A program was started. Both sides use this type.
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Start {
    pub pid: u32,
    /// The name, filled up with zeros.
    pub name: [u8; 16],
}
