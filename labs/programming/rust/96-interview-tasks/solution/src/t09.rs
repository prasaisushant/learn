use std::time::{Duration, Instant};

/// Allows `per_second` requests per second on average, and up to `burst` at once.
pub struct Limiter {
    per_second: f64,
    burst: f64,
    tokens: f64,
    last: Instant,
}

impl Limiter {
    /// At the beginning, the bucket is full.
    pub fn new(per_second: u32, burst: u32, now: Instant) -> Self {
        let burst = f64::from(burst);
        Limiter { per_second: f64::from(per_second), burst, tokens: burst, last: now }
    }

    /// `Ok` if the request may pass. Otherwise the time after which it is worth asking again.
    pub fn check(&mut self, now: Instant) -> Result<(), Duration> {
        let passed = now.saturating_duration_since(self.last);
        self.last = self.last.max(now);
        self.tokens = (self.tokens + passed.as_secs_f64() * self.per_second).min(self.burst);
        if self.tokens >= 1.0 {
            self.tokens -= 1.0;
            return Ok(());
        }
        Err(Duration::from_secs_f64((1.0 - self.tokens) / self.per_second))
    }
}
