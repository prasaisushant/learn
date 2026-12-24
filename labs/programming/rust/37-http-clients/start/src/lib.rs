//! Orders beans from a supplier who is not always well.

use reqwest::{Client, StatusCode};
use std::sync::Mutex;
use std::time::{Duration, Instant};

/// How long to wait after the given attempt (1, 2, 3 ...).
/// At most 100 ms, 200 ms, 400 ms ... but never more than 5 seconds.
/// `chance` between 0 and 1 picks a point between 0 and this maximum.
pub fn pause(attempt: u32, chance: f64) -> Duration {
    todo!("part 1: {attempt} {chance}")
}

#[derive(Debug, Clone, Copy)]
#[expect(dead_code, reason = "delete this line when you begin with part 2")]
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
        todo!("part 2: {:?} {:?} {now:?}", self.state, self.rest)
    }

    /// Tells the fuse how a request has ended.
    pub fn report(&mut self, good: bool, now: Instant) {
        todo!("part 2: {good} {} {now:?}", self.allowed_failures)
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
        todo!(
            "part 3: {kilos} kg, {} tries, {:?}, {}, {:?}",
            self.tries,
            self.client,
            self.url,
            self.breaker
        )
    }
}
