use std::time::{Duration, Instant};

/// Allows `per_second` requests per second on average, and up to `burst` at once.
pub struct Limiter {
    // your fields
}

impl Limiter {
    /// At the beginning, the bucket is full.
    pub fn new(per_second: u32, burst: u32, now: Instant) -> Self {
        todo!()
    }

    /// `Ok` if the request may pass. Otherwise the time after which it is worth asking again.
    pub fn check(&mut self, now: Instant) -> Result<(), Duration> {
        todo!()
    }
}
