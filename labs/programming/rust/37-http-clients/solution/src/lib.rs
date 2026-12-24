//! Orders beans from a supplier who is not always well.

use reqwest::{Client, StatusCode};
use std::sync::{Mutex, PoisonError};
use std::time::{Duration, Instant};

/// How long to wait after the given attempt (1, 2, 3 ...).
/// At most 100 ms, 200 ms, 400 ms ... but never more than 5 seconds.
/// `chance` between 0 and 1 picks a point between 0 and this maximum.
pub fn pause(attempt: u32, chance: f64) -> Duration {
    let longest = Duration::from_millis(100)
        .saturating_mul(2_u32.saturating_pow(attempt.saturating_sub(1)))
        .min(Duration::from_secs(5));
    longest.mul_f64(chance)
}

#[derive(Debug, Clone, Copy)]
enum State {
    Closed { failures: u32 },
    Open { since: Instant },
    HalfOpen,
}

/// A fuse: after too many failures in a row, nobody gets through for a while.
#[derive(Debug)]
pub struct Breaker {
    state: State,
    allowed_failures: u32,
    rest: Duration,
}

impl Breaker {
    pub fn new(allowed_failures: u32, rest: Duration) -> Self {
        let state = State::Closed { failures: 0 };
        Breaker {
            state,
            allowed_failures,
            rest,
        }
    }

    /// May a request go out now? After the rest, exactly one may, as a trial.
    pub fn allows(&mut self, now: Instant) -> bool {
        match self.state {
            State::Closed { .. } => true,
            State::HalfOpen => false,
            State::Open { since } if now.duration_since(since) >= self.rest => {
                self.state = State::HalfOpen;
                true
            }
            State::Open { .. } => false,
        }
    }

    /// Tells the fuse how a request has ended.
    pub fn report(&mut self, good: bool, now: Instant) {
        self.state = match self.state {
            _ if good => State::Closed { failures: 0 },
            State::Closed { failures } if failures + 1 < self.allowed_failures => State::Closed {
                failures: failures + 1,
            },
            State::Open { since } => State::Open { since },
            State::Closed { .. } | State::HalfOpen => State::Open { since: now },
        };
    }
}

#[derive(Debug, Clone, PartialEq)]
pub enum Outcome {
    Accepted,
    /// A clear no.
    Refused(StatusCode),
    /// Nobody knows. Try later with the same key.
    Unknown,
    /// The fuse is open, nothing was sent.
    NotSent,
}

pub struct Supplier {
    client: Client,
    url: String,
    breaker: Mutex<Breaker>,
    tries: u32,
}

impl Supplier {
    pub fn new(url: &str, tries: u32, breaker: Breaker) -> reqwest::Result<Self> {
        let client = Client::builder()
            .connect_timeout(Duration::from_secs(1))
            .timeout(Duration::from_millis(500))
            .build()?;
        Ok(Supplier {
            client,
            url: url.into(),
            breaker: Mutex::new(breaker),
            tries,
        })
    }

    /// Orders once, however many requests that takes.
    pub async fn order(&self, kilos: u32) -> Outcome {
        let key = format!("{:032x}", fastrand::u128(..));
        let mut outcome = Outcome::NotSent;
        for attempt in 1..=self.tries {
            if !self.with_breaker(|b| b.allows(Instant::now())) {
                return outcome;
            }
            outcome = self.once(&key, kilos).await;
            let good = outcome != Outcome::Unknown;
            self.with_breaker(|b| b.report(good, Instant::now()));
            if good {
                return outcome;
            }
            if attempt < self.tries {
                tokio::time::sleep(pause(attempt, fastrand::f64())).await;
            }
        }
        outcome
    }

    async fn once(&self, key: &str, kilos: u32) -> Outcome {
        let request = self.client.post(&self.url).header("Idempotency-Key", key);
        match request.body(kilos.to_string()).send().await {
            Ok(r) if r.status().is_success() => Outcome::Accepted,
            Ok(r) if r.status() == StatusCode::TOO_MANY_REQUESTS => Outcome::Unknown,
            Ok(r) if r.status().is_client_error() => Outcome::Refused(r.status()),
            _ => Outcome::Unknown,
        }
    }

    fn with_breaker<T>(&self, action: impl FnOnce(&mut Breaker) -> T) -> T {
        action(&mut self.breaker.lock().unwrap_or_else(PoisonError::into_inner))
    }
}
